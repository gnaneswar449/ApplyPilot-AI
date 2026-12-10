import base64
from email.message import EmailMessage

import httpx


def build_gmail_message(recipient: str, subject: str, body: str) -> dict[str, str]:
    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii").rstrip("=")
    return {"raw": raw}


def build_graph_message(recipient: str, subject: str, body: str) -> dict:
    return {
        "message": {
            "subject": subject,
            "body": {"contentType": "Text", "content": body},
            "toRecipients": [{"emailAddress": {"address": recipient}}],
        },
        "saveToSentItems": True,
    }


async def deliver_email(provider: str, access_token: str, recipient: str, subject: str, body: str) -> str | None:
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    if provider == "gmail":
        url = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
        payload = build_gmail_message(recipient, subject, body)
    elif provider == "outlook":
        url = "https://graph.microsoft.com/v1.0/me/sendMail"
        payload = build_graph_message(recipient, subject, body)
    else:
        raise ValueError("Unsupported mailbox provider")
    async with httpx.AsyncClient(timeout=25) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        if provider == "gmail":
            return response.json().get("id")
    return None


def generate_outreach_draft(
    *,
    candidate_name: str | None,
    role: str,
    company: str,
    profile_summary: str | None,
    skills: list[str],
) -> tuple[str, str]:
    subject = f"Interest in {role} opportunities at {company}"[:255]
    greeting = f"Hello {candidate_name.strip()}," if candidate_name and candidate_name.strip() else "Hello,"
    lines = [greeting, "", f"I came across the {role} opportunity at {company} and wanted to introduce myself."]
    summary = (profile_summary or "").strip()
    if summary:
        lines.extend(["", summary[:800]])
    if skills:
        lines.extend(["", f"My background includes {', '.join(skills[:6])}."])
    lines.extend([
        "",
        "If you are the right person to speak with, would you be open to a brief conversation about the role and your team's needs?",
        "",
        "Thank you for your time,",
        candidate_name.strip() if candidate_name and candidate_name.strip() else "[Your name]",
    ])
    return subject, "\n".join(lines)

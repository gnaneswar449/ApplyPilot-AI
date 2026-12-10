import base64
from email import message_from_bytes
from email.policy import default

from app.services.email_outreach import build_gmail_message, build_graph_message, generate_outreach_draft


def test_gmail_payload_is_base64url_mime_with_expected_recipient_and_content():
    payload = build_gmail_message("recruiter@example.com", "Interest in a role", "Hello there")
    raw = payload["raw"]
    decoded = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
    message = message_from_bytes(decoded, policy=default)
    assert message["To"] == "recruiter@example.com"
    assert message["Subject"] == "Interest in a role"
    assert message.get_content().strip() == "Hello there"


def test_graph_payload_uses_plain_text_and_single_recipient():
    payload = build_graph_message("recruiter@example.com", "Hello", "Would you chat?")
    assert payload["message"]["body"] == {"contentType": "Text", "content": "Would you chat?"}
    assert payload["message"]["toRecipients"] == [{"emailAddress": {"address": "recruiter@example.com"}}]
    assert payload["saveToSentItems"] is True


def test_outreach_draft_uses_only_provided_candidate_facts():
    subject, body = generate_outreach_draft(
        candidate_name="Ada Lovelace",
        role="Platform Engineer",
        company="Analytical Engines",
        profile_summary="I build reliable backend services.",
        skills=["Python", "PostgreSQL"],
    )
    assert subject == "Interest in Platform Engineer opportunities at Analytical Engines"
    assert "I build reliable backend services." in body
    assert "Python, PostgreSQL" in body
    assert "10 years" not in body

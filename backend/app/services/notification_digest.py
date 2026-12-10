from datetime import date, datetime
from email.message import EmailMessage
import smtplib
from typing import Any

from app.core.config import settings


def deadline_stage(deadline: datetime, today: date) -> tuple[str, int] | None:
    days_left = (deadline.date() - today).days
    if days_left == 3:
        return "three_day", days_left
    if days_left == 1:
        return "one_day", days_left
    return None


def digest_summary(new_jobs: list[dict[str, Any]], deadlines: list[dict[str, Any]], applications: list[dict[str, Any]], email_alerts: list[dict[str, Any]] | None = None) -> str:
    parts = []
    if new_jobs:
        parts.append(f"{len(new_jobs)} new job { 'opportunities' if len(new_jobs) != 1 else 'opportunity' }")
    if deadlines:
        parts.append(f"{len(deadlines)} upcoming application { 'deadlines' if len(deadlines) != 1 else 'deadline' }")
    if applications:
        parts.append(f"{len(applications)} application { 'updates' if len(applications) != 1 else 'update' }")
    if email_alerts:
        parts.append(f"{len(email_alerts)} email job alert{'' if len(email_alerts) == 1 else 's'} to review")
    if not parts:
        return "No new job-search activity today."
    return "Your daily job-search digest: " + ", ".join(parts) + "."


def build_digest_email(name: str | None, summary: str, jobs: list[dict[str, Any]], deadlines: list[dict[str, Any]], applications: list[dict[str, Any]], email_alerts: list[dict[str, Any]] | None = None) -> str:
    lines = [f"Hello {name.strip()}," if name and name.strip() else "Hello,", "", summary, ""]
    groups = (("New opportunities", jobs), ("Upcoming deadlines", deadlines), ("Application updates", applications), ("Email alerts to review", email_alerts or []))
    for heading, entries in groups:
        if not entries:
            continue
        lines.extend([heading, "-" * len(heading)])
        for item in entries[:10]:
            label = item.get("title") or item.get("company") or "Update"
            company = item.get("company")
            date_value = item.get("deadline") or item.get("status")
            url = item.get("url")
            detail = " · ".join(str(value) for value in (company, date_value) if value)
            lines.append(f"• {label}{f' — {detail}' if detail else ''}")
            if url:
                lines.append(f"  {url}")
        lines.append("")
    lines.extend(["Open ApplyPilot to review your inbox and application tracker.", ""])
    return "\n".join(lines)


def smtp_configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_from)


def send_digest_email(to_address: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = to_address
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
        server.starttls()
        if settings.smtp_user:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(message)

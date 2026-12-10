from typing import Any, Optional

from app.services.resume_parser import extract_sections


def prepare_application_packet(opportunity: Any, profile: Optional[Any], resume_text: str = "") -> dict[str, Any]:
    """Draft a conservative packet from user-provided profile and resume facts."""
    name = (getattr(profile, "full_name", None) or "").strip()
    summary = (getattr(profile, "summary", None) or "").strip()
    skills = extract_sections(resume_text).skills if resume_text else []
    greeting = f"Dear {opportunity.company} Hiring Team,"
    paragraphs = [
        f"I am writing to express my interest in the {opportunity.title} role at {opportunity.company}.",
    ]
    if summary:
        paragraphs.append(summary)
    if skills:
        relevant = [skill for skill in skills if skill.casefold() in (opportunity.description or "").casefold() or skill.casefold() in " ".join(opportunity.required_skills or []).casefold()]
        selected = relevant[:8] or skills[:8]
        paragraphs.append(f"Skills from my resume that may be relevant include {', '.join(selected)}.")
    paragraphs.append("I would welcome the opportunity to discuss how my background aligns with the role. Thank you for your consideration.")
    paragraphs.append(f"Sincerely,\n{name}" if name else "Sincerely,")
    return {
        "title": opportunity.title,
        "company": opportunity.company,
        "cover_letter": "\n\n".join([greeting, *paragraphs]),
        "form_answers": {},
        "status": "draft",
    }


ALLOWED_TRANSITIONS = {
    "draft": {"approved"},
    "approved": {"submitted", "withdrawn"},
    "submitted": {"interview", "rejected", "withdrawn"},
    "interview": {"rejected", "withdrawn"},
    "rejected": set(),
    "withdrawn": set(),
}


def validate_status_transition(current: str, target: str) -> None:
    if target not in ALLOWED_TRANSITIONS.get(current, set()):
        raise ValueError(f"Cannot change application status from {current} to {target}.")

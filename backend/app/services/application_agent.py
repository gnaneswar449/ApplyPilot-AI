from typing import Any, Optional

from app.services.resume_parser import extract_sections
from app.services.resume_studio import build_tailored_resume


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


def prepare_application_materials(opportunity: Any, profile: Optional[Any], resume_text: str = "") -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Prepare a packet and, when source text exists, a role-specific ATS-reviewed resume version."""
    packet = prepare_application_packet(opportunity, profile, resume_text)
    if not resume_text.strip():
        return packet, None
    rendered_text, analysis = build_tailored_resume(
        resume_text,
        opportunity.title,
        opportunity.company,
        opportunity.description or "",
    )
    requested = analysis["requested_keywords"]
    keyword_score = round(len(analysis["matched_keywords"]) / len(requested) * 100) if requested else None
    version = {
        "title": f"{opportunity.title} · {opportunity.company}"[:255],
        "content": {
            "target_role": opportunity.title,
            "company": opportunity.company,
            "job_description": opportunity.description or "",
            "ats_analysis": analysis,
            "source_resume_id": None,
        },
        "rendered_text": rendered_text,
        "match_score": keyword_score,
        "is_master": False,
        "export_status": "ready",
    }
    return packet, version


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

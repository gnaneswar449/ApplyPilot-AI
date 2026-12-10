import re
from typing import Any

from app.services.resume_parser import COMMON_SKILLS

SECTION_LABELS = {
    "experience": ("experience", "employment", "work history"),
    "education": ("education", "academic"),
    "skills": ("skills", "technical skills", "core competencies"),
}


def _contains_skill(text: str, skill: str) -> bool:
    escaped = re.escape(skill).replace(r"\ ", r"\s+")
    left = r"(?<!\w)" if skill[0].isalnum() else ""
    right = r"(?!\w)" if skill[-1].isalnum() else ""
    return bool(re.search(f"{left}{escaped}{right}", text, flags=re.IGNORECASE))


def _present_skills(text: str) -> list[str]:
    return [skill for skill in COMMON_SKILLS if _contains_skill(text, skill)]


def analyze_resume(resume_text: str, job_description: str = "") -> dict[str, Any]:
    """Provide transparent structural and keyword checks; never infer experience."""
    jd_lower = job_description.casefold()
    present = _present_skills(resume_text)
    requested = [skill for skill in COMMON_SKILLS if _contains_skill(jd_lower, skill)]
    matched = [skill for skill in requested if skill in present]
    missing = [skill for skill in requested if skill not in present]
    checks = [
        {"id": "contact_email", "label": "Email address", "passed": bool(re.search(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", resume_text)), "severity": "warning"},
        {"id": "contact_phone", "label": "Phone number", "passed": bool(re.search(r"(?:\+?\d[\d ().-]{7,}\d)", resume_text)), "severity": "warning"},
    ]
    for section, aliases in SECTION_LABELS.items():
        found = any(re.search(rf"(?im)^\s*{re.escape(alias)}\s*:?[ \t]*$", resume_text) for alias in aliases)
        checks.append({"id": f"section_{section}", "label": f"{section.title()} section", "passed": found, "severity": "suggestion"})
    word_count = len(re.findall(r"\b[\w+#.-]+\b", resume_text))
    checks.append({"id": "resume_length", "label": "Readable resume length", "passed": 150 <= word_count <= 1200, "severity": "suggestion", "detail": f"{word_count} words"})
    score = round(sum(1 for check in checks if check["passed"]) / len(checks) * 70)
    if requested:
        score += round(len(matched) / len(requested) * 30)
    else:
        score += 15 if present else 0
    return {
        "score": min(score, 100),
        "checks": checks,
        "word_count": word_count,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "requested_keywords": requested,
        "summary": "ATS checks are guidance only; review the resume against the employer's application instructions.",
    }


def build_tailored_resume(resume_text: str, target_role: str, company: str, job_description: str) -> tuple[str, dict[str, Any]]:
    """Create a traceable variant while preserving the user's source verbatim."""
    analysis = analyze_resume(resume_text, job_description)
    relevant = analysis["matched_keywords"]
    heading = ["ROLE TARGETING", target_role.strip()]
    if company.strip():
        heading.append(f"Company: {company.strip()}")
    if relevant:
        heading.extend(["", "Relevant skills already present in your source resume", ", ".join(relevant)])
    heading.extend(["", "ORIGINAL RESUME", resume_text.strip()])
    return "\n".join(heading), analysis

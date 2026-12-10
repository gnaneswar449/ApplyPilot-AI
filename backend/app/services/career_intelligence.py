import re
from collections import Counter
from typing import Any

from app.services.resume_parser import COMMON_SKILLS

_SKILL_LABELS = {
    "api": "API", "aws": "AWS", "c#": "C#", "c++": "C++", "ci/cd": "CI/CD",
    "css": "CSS", "gcp": "GCP", "go": "Go", "html": "HTML", "javascript": "JavaScript",
    "mongodb": "MongoDB", "mysql": "MySQL", "nlp": "NLP", "node.js": "Node.js",
    "postgresql": "PostgreSQL", "rest": "REST", "sql": "SQL", "tdd": "TDD",
    "typescript": "TypeScript", "vue": "Vue.js",
}


def _label(value: str) -> str:
    clean = value.strip()
    return _SKILL_LABELS.get(clean.casefold(), clean.title())


def _contains_term(text: str, term: str) -> bool:
    pattern = rf"(?<![\w]){re.escape(term.strip())}(?![\w])"
    return bool(re.search(pattern, text, flags=re.IGNORECASE))


def _unique(values: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        clean = value.strip()
        key = clean.casefold()
        if clean and key not in seen:
            seen.add(key)
            result.append(clean)
    return result


def _role_skills(role: dict[str, Any]) -> list[str]:
    description = role.get("description") or ""
    required = role.get("required_skills") or []
    preferred = role.get("preferred_skills") or []
    detected = [skill for skill in COMMON_SKILLS if _contains_term(description, skill)]
    return _unique([*(_label(skill) for skill in required), *(_label(skill) for skill in preferred), *(_label(skill) for skill in detected)])


def analyze_career_intelligence(
    *,
    roles: list[dict[str, Any]],
    profile_skills: list[str] | None = None,
    resume_text: str = "",
) -> dict[str, Any]:
    """Compare declared candidate evidence with requested role skills and derive coaching prompts."""
    candidate_skills = _unique([
        *(_label(skill) for skill in profile_skills or []),
        *(_label(skill) for skill in COMMON_SKILLS if _contains_term(resume_text, skill)),
    ])
    candidate_keys = {skill.casefold() for skill in candidate_skills}

    analyzed_roles = []
    gap_occurrences: Counter[str] = Counter()
    gap_role_counts: Counter[str] = Counter()
    requested_total = 0
    matched_total = 0
    for role in roles:
        requested = _role_skills(role)
        matched = [skill for skill in requested if skill.casefold() in candidate_keys]
        gaps = [skill for skill in requested if skill.casefold() not in candidate_keys]
        for skill in gaps:
            gap_occurrences[skill] += 1
            gap_role_counts[skill] += 1
        requested_total += len(requested)
        matched_total += len(matched)
        analyzed_roles.append({
            "title": role.get("title") or "Target role",
            "company": role.get("company"),
            "requested_skills": requested,
            "matched_skills": matched,
            "skill_gaps": gaps,
            "coverage_percent": round(len(matched) / len(requested) * 100) if requested else None,
        })

    priorities = [
        {
            "skill": skill,
            "priority": "High" if count >= 2 else "Focused",
            "appears_in_roles": gap_role_counts[skill],
            "next_step": f"Review a small project or practice task that uses {skill}, then reassess it against the role requirements.",
        }
        for skill, count in gap_occurrences.most_common(12)
    ]

    questions = []
    gaps = [skill for role in analyzed_roles for skill in role["skill_gaps"]]
    matched = [skill for role in analyzed_roles for skill in role["matched_skills"]]
    role_label = next((role["title"] for role in analyzed_roles), "this role")
    for skill in _unique(gaps)[:3]:
        questions.append({
            "question": f"{role_label} asks for {skill}. How would you assess your current experience with it and plan your first steps on a task that uses it?",
            "focus": skill,
            "type": "skills reflection",
        })
    for skill in _unique(matched)[:3]:
        questions.append({
            "question": f"Tell me about a project where you used {skill}. What problem did you solve, what choices did you make, and what would you improve?",
            "focus": skill,
            "type": "experience example",
        })

    return {
        "candidate_skills": candidate_skills,
        "roles": analyzed_roles,
        "overall_coverage_percent": round(matched_total / requested_total * 100) if requested_total else None,
        "learning_priorities": priorities,
        "interview_questions": questions,
        "evidence_note": "Skills come from your saved profile and parsed master resume. A missing skill means it was not found in those sources; review the evidence before drawing conclusions.",
    }

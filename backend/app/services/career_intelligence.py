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

_ROLE_PATHWAYS: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
    (("data analyst", "business intelligence", "bi analyst"), (
        "SQL", "Excel", "Python", "Statistics", "Data Visualization", "Data Storytelling",
    )),
    (("data scientist", "machine learning engineer"), (
        "Python", "SQL", "Statistics", "Machine Learning", "Pandas", "Scikit-learn",
    )),
    (("product manager", "product owner"), (
        "User Research", "Product Strategy", "Product Analytics", "Roadmapping",
        "Stakeholder Management", "Prioritization",
    )),
    (("marketing manager", "digital marketer", "marketing specialist"), (
        "SEO", "Content Marketing", "Copywriting", "Campaign Management",
        "Marketing Analytics", "Google Analytics",
    )),
    (("account executive", "sales representative", "business development", "sales development"), (
        "Prospecting", "CRM", "Lead Generation", "Negotiation", "Pipeline Management",
        "Account Management",
    )),
    (("ux designer", "ui designer", "product designer", "user experience designer"), (
        "User Research", "Figma", "Wireframing", "Prototyping", "Usability Testing",
        "Accessibility",
    )),
    (("project manager", "program manager"), (
        "Project Planning", "Agile", "Stakeholder Management", "Risk Management", "Jira", "Budgeting",
    )),
    (("customer support", "customer success", "support specialist"), (
        "Customer Support", "Troubleshooting", "CRM", "Written Communication", "Knowledge Base", "Zendesk",
    )),
    (("backend engineer", "back-end engineer", "api engineer"), (
        "Python", "API", "PostgreSQL", "Docker", "AWS", "Testing",
    )),
    (("frontend engineer", "front-end engineer", "web developer"), (
        "JavaScript", "TypeScript", "React", "CSS", "Accessibility", "Testing",
    )),
    (("devops engineer", "platform engineer", "site reliability"), (
        "Linux", "Docker", "Kubernetes", "CI/CD", "Terraform", "AWS",
    )),
    (("cybersecurity analyst", "security analyst"), (
        "Linux", "Networking", "SIEM", "Incident Response", "Python", "Cloud",
    )),
]

_NEXT_STEPS = {
    "sql": "Analyze a sample dataset with joins, aggregations, and one window function.",
    "excel": "Build a reusable spreadsheet and summarize the decision it supports.",
    "python": "Automate one role-relevant task and record the result.",
    "statistics": "Analyze a small sample and explain the metric and uncertainty.",
    "data visualization": "Turn a public dataset into a chart with one clear takeaway.",
    "data storytelling": "Present one finding, its evidence, and the action it supports.",
    "user research": "Interview three target users and group their needs into themes.",
    "product strategy": "Write a one-page brief with user, problem, outcome, and trade-off.",
    "product analytics": "Define an activation metric and map a simple user funnel.",
    "roadmapping": "Rank three features by impact, effort, and a measurable goal.",
    "stakeholder management": "Write a decision note with options, owner, and open risks.",
    "prioritization": "Rank a small backlog by impact, effort, and risk.",
    "seo": "Audit one page and propose three improvements based on search intent.",
    "content marketing": "Plan three useful pieces for one audience and funnel stage.",
    "copywriting": "Rewrite one product message for a specific audience and goal.",
    "campaign management": "Draft a campaign brief with audience and conversion target.",
    "marketing analytics": "Report how one campaign turns reach into qualified leads.",
    "google analytics": "Build a report that connects one source to conversions.",
    "prospecting": "Build a short account list and write two tailored openers.",
    "crm": "Update a sample pipeline with stage, next action, owner, and due date.",
    "lead generation": "Define one target segment and test a source for qualified leads.",
    "negotiation": "Role-play a deal and prepare your alternatives and close.",
    "pipeline management": "Review a sample pipeline for stage and next-step gaps.",
    "account management": "Prepare a customer review with outcomes, risks, and next steps.",
    "figma": "Prototype one key flow and test it with three people.",
    "wireframing": "Sketch a core user flow before adding visual detail.",
    "prototyping": "Build a clickable prototype and test one important task.",
    "usability testing": "Observe three users complete one task and record friction points.",
    "accessibility": "Audit one page with a keyboard and fix its focus and labels.",
    "project planning": "Create a one-page plan with milestones, owners, and dependencies.",
    "agile": "Plan a short sprint around one measurable goal and review criteria.",
    "risk management": "Create a risk list with likelihood, impact, and mitigation.",
    "jira": "Track a small task from backlog through accepted completion.",
    "budgeting": "Estimate a small project and compare planned and actual costs.",
    "customer support": "Resolve three sample cases with clear diagnosis and follow-up.",
    "troubleshooting": "Write a reproducible issue report and verify the fix.",
    "written communication": "Write a concise customer response with clear next steps.",
    "knowledge base": "Turn one recurring issue into a short step-by-step article.",
    "docker": "Containerize a small service with a health check and clear configuration.",
    "kubernetes": "Deploy a small service and practice scaling and rollback.",
    "ci/cd": "Automate tests and builds when a branch is updated.",
    "terraform": "Provision one development resource with a reusable module.",
    "aws": "Deploy a small project and document its identity and storage choices.",
    "linux": "Run a small service, inspect its logs, and document recovery steps.",
    "api": "Design one endpoint and test success, error, and authorization cases.",
    "postgresql": "Model a small dataset and optimize one query with an index.",
    "networking": "Trace a request and explain DNS, TLS, and routing failure points.",
    "incident response": "Walk through an alert, containment steps, and follow-up actions.",
    "siem": "Write one detection query against a sample log dataset.",
    "testing": "Add focused checks for one critical workflow and its edge cases.",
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
    title = role.get("title") or ""
    description = role.get("description") or ""
    required = role.get("required_skills") or []
    preferred = role.get("preferred_skills") or []
    detected = [skill for skill in COMMON_SKILLS if _contains_term(description, skill)]
    explicit = _unique([*(_label(skill) for skill in required), *(_label(skill) for skill in preferred), *(_label(skill) for skill in detected)])
    if len(explicit) >= 3:
        return explicit

    title_key = title.casefold()
    pathway = next(
        (skills for aliases, skills in _ROLE_PATHWAYS if any(alias in title_key for alias in aliases)),
        (),
    )
    return _unique([*explicit, *pathway])


def _next_step(skill: str) -> str:
    return _NEXT_STEPS.get(
        skill.casefold(),
        f"Complete one small {skill} task that mirrors the target role, then save the result as evidence.",
    )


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
            "next_step": _next_step(skill),
        }
        for skill, count in gap_occurrences.most_common(6)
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
        "evidence_note": "Role baselines complement skills listed in the selected job posts. Missing skills were not found in your profile or resume; confirm them against the employer’s requirements.",
    }

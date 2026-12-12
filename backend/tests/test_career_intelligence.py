from types import SimpleNamespace
from uuid import UUID, uuid4

from pydantic import ValidationError

from app.schemas.career_intelligence import CareerIntelligenceRequest, RoleRecommendation
from app.services.career_intelligence import analyze_career_intelligence


def test_career_request_requires_nonblank_role_input_and_limits_selected_roles():
    try:
        CareerIntelligenceRequest(job_description="   ")
        raise AssertionError("blank descriptions must be rejected")
    except ValidationError:
        pass
    assert CareerIntelligenceRequest(job_description="Python developer role").job_description
    assert CareerIntelligenceRequest(target_role="Data Analyst").target_role == "Data Analyst"
    try:
        CareerIntelligenceRequest(target_role="   ")
        raise AssertionError("a blank target role must be rejected")
    except ValidationError:
        pass
    try:
        CareerIntelligenceRequest(opportunity_ids=[uuid4() for _ in range(11)])
        raise AssertionError("more than 10 opportunities must be rejected")
    except ValidationError:
        pass


def test_role_recommendations_serialize_orm_style_objects():
    recommendation = RoleRecommendation.model_validate(SimpleNamespace(
        id=UUID("00000000-0000-0000-0000-000000000001"),
        title="Engineer", company="Example", match_score=88,
        eligibility_status="eligible", source_platform="remote_ok",
        original_application_url="https://jobs.example/1",
    ))
    assert recommendation.match_score == 88


def test_skill_gap_analysis_uses_profile_and_resume_evidence_only():
    result = analyze_career_intelligence(
        roles=[{
            "title": "Backend Engineer",
            "company": "Example",
            "description": "We use Python, PostgreSQL, Docker, and Kubernetes.",
            "required_skills": ["PostgreSQL", "Terraform"],
        }],
        profile_skills=["Python"],
        resume_text="Built an API with Docker and PostgreSQL.",
    )

    assert {"Python", "Docker", "PostgreSQL", "API"}.issubset(set(result["candidate_skills"]))
    assert result["roles"][0]["matched_skills"] == ["PostgreSQL", "Python", "Docker"]
    assert result["roles"][0]["skill_gaps"] == ["Terraform", "Kubernetes"]
    assert result["roles"][0]["coverage_percent"] == 60
    assert "not found" in result["evidence_note"]


def test_learning_priorities_rank_skills_repeated_across_roles():
    result = analyze_career_intelligence(
        roles=[
            {"title": "API Engineer", "description": "Kubernetes, Terraform, Python"},
            {"title": "Platform Engineer", "description": "Kubernetes, Terraform, Docker"},
        ],
        profile_skills=["Python"],
    )

    assert result["learning_priorities"][0]["skill"] == "Kubernetes"
    assert result["learning_priorities"][0]["priority"] == "High"
    assert result["learning_priorities"][0]["appears_in_roles"] == 2
    assert result["overall_coverage_percent"] == 17


def test_interview_questions_are_based_on_matched_and_missing_skills():
    result = analyze_career_intelligence(
        roles=[{"title": "Data Analyst", "description": "Use Python, SQL, and Tableau."}],
        profile_skills=["SQL"],
        resume_text="Python automation experience",
    )

    questions = result["interview_questions"]
    assert questions
    assert all(question["focus"] in {"Tableau", "Python", "SQL"} for question in questions)
    assert any("Tableau" in question["question"] for question in questions)
    assert any("Tell me about a project" in question["question"] for question in questions)


def test_skill_match_uses_token_boundaries():
    result = analyze_career_intelligence(
        roles=[{"title": "Go Engineer", "description": "Google Cloud experience is useful."}],
        profile_skills=[],
        resume_text="I used Google products.",
    )
    assert "Go" not in result["candidate_skills"]
    assert "Go" not in result["roles"][0]["matched_skills"]


def test_role_only_analysis_creates_a_relevant_data_analyst_roadmap():
    result = analyze_career_intelligence(
        roles=[{"title": "Data Analyst", "description": ""}],
        profile_skills=["SQL"],
    )

    role = result["roles"][0]
    assert role["requested_skills"] == ["SQL", "Excel", "Python", "Statistics", "Data Visualization", "Data Storytelling"]
    assert role["matched_skills"] == ["SQL"]
    assert role["coverage_percent"] == 17
    assert result["learning_priorities"][0]["skill"] == "Excel"
    assert result["learning_priorities"][0]["next_step"] == "Build a reusable spreadsheet and summarize the decision it supports."


def test_product_role_roadmap_uses_short_role_specific_actions():
    result = analyze_career_intelligence(
        roles=[{"title": "Product Manager", "description": ""}],
        profile_skills=["User Research", "Product Strategy"],
        resume_text="I have led user research and wrote product strategy briefs.",
    )

    assert result["roles"][0]["matched_skills"][:2] == ["User Research", "Product Strategy"]
    assert result["learning_priorities"]
    assert "activation metric" in next(
        item["next_step"] for item in result["learning_priorities"] if item["skill"] == "Product Analytics"
    )

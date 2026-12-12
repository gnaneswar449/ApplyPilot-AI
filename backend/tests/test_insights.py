from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.api.v1.endpoints.insights import analyze_career_path
from app.schemas.career_intelligence import CareerIntelligenceRequest


class EmptyResult:
    def scalar_one_or_none(self):
        return None

    def scalars(self):
        return self

    def all(self):
        return []


class EmptySession:
    async def execute(self, _query):
        return EmptyResult()


@pytest.mark.asyncio
async def test_role_only_request_reaches_analysis_as_target_role(monkeypatch):
    captured = {}

    def fake_analyze(**kwargs):
        captured.update(kwargs)
        return {
            "candidate_skills": [],
            "roles": [{"title": "Data Analyst"}],
            "overall_coverage_percent": None,
            "learning_priorities": [],
            "interview_questions": [],
            "evidence_note": "Use the role description to refine this starter roadmap.",
        }

    monkeypatch.setattr("app.api.v1.endpoints.insights.analyze_career_intelligence", fake_analyze)
    response = await analyze_career_path(
        CareerIntelligenceRequest(target_role="Data Analyst"),
        SimpleNamespace(id=uuid4()),
        EmptySession(),
    )

    assert captured["roles"] == [{
        "title": "Data Analyst",
        "company": None,
        "description": "",
        "required_skills": [],
        "preferred_skills": [],
    }]
    assert response["roles"] == [{"title": "Data Analyst"}]
    assert response["recommended_roles"] == []

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

import app.models.profile  # noqa: F401 - register related ORM models before constructing rows
import app.models.resume  # noqa: F401
from app.api.v1.endpoints.opportunities import list_opportunities
from app.models.opportunity import Opportunity


class FakeResult:
    def __init__(self, count=0, rows=None, item=None):
        self.count = count
        self.rows = rows or []
        self.item = item

    def scalar_one(self):
        return self.count

    def all(self):
        return self.rows

    def scalar_one_or_none(self):
        return self.item


class FakeSession:
    def __init__(self, opportunity):
        self.opportunity = opportunity
        self.statements = []

    async def execute(self, statement):
        self.statements.append(statement)
        if len(self.statements) <= 3:
            return FakeResult(item=None)
        return FakeResult(rows=[(self.opportunity, "fresh")])


@pytest.mark.asyncio
async def test_list_opportunities_returns_page_and_builds_filters():
    user_id = uuid4()
    opportunity = Opportunity(
        id=uuid4(),
        user_id=user_id,
        title="Platform Engineer",
        company="Acme",
        company_website=None,
        description="Build reliable systems",
        required_skills=["Python"],
        preferred_skills=None,
        education_requirements=None,
        experience_requirements=None,
        location="Remote / USA",
        work_mode="remote",
        employment_type="full-time",
        salary_range=None,
        posted_date=None,
        last_verified_date=datetime.now(timezone.utc),
        application_deadline=None,
        source_platform="Remote OK",
        original_application_url="https://remoteok.com/remote-jobs/example",
        is_duplicate=False,
        duplicate_of_id=None,
        match_score=None,
        match_explanation=None,
    )
    session = FakeSession(opportunity)

    page = await list_opportunities(
        current_user=type("UserRef", (), {"id": user_id})(),
        db=session,
        limit=10,
        offset=0,
        q="engineer",
        company="Acme",
        location="remote",
        source="Remote OK",
        work_mode="remote",
        employment_type="full-time",
        freshness="fresh",
        include_duplicates=False,
        sort="recent",
    )

    assert page["total"] == 1
    assert page["items"][0]["title"] == "Platform Engineer"
    assert page["items"][0]["freshness_status"] == "fresh"
    statement = str(session.statements[3].compile(dialect=postgresql.dialect())).lower()
    assert "ilike" in statement
    assert "is_duplicate is false" in statement
    assert "last_verified_date" in statement

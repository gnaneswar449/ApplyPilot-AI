from types import SimpleNamespace

import pytest

from app.api.v1.endpoints.connectors import deduplicate_fetched_jobs
from app.services.connector import ConnectorFactory, ConnectorStatus
from app.services.connectors.remote_ok import (
    RemoteOkConnector,
    normalize_remote_ok_job,
    parse_remote_ok_date,
)


def test_remote_ok_job_normalizes_to_connector_contract():
    job = normalize_remote_ok_job(
        {
            "id": 123,
            "position": "Python Engineer",
            "company": "Example Co",
            "company_url": "https://example.com",
            "location": "Worldwide",
            "tags": ["Python", "API"],
            "salary_min": 90000,
            "salary_max": 120000,
            "salary_currency": "USD",
            "date": "2026-12-01T10:00:00+00:00",
            "url": "https://remoteok.com/remote-jobs/123-python-engineer",
        }
    )

    assert job is not None
    assert job.id == "123"
    assert job.title == "Python Engineer"
    assert job.required_skills == ["Python", "API"]
    assert job.work_mode == "remote"
    assert job.salary_range == "90000–120000 USD"
    assert job.source_platform == "Remote OK"
    assert job.original_application_url.startswith("https://remoteok.com/")


def test_fetched_jobs_with_repeated_source_ids_keep_one_latest_listing():
    jobs = [
        SimpleNamespace(id="job-1", title="Older title"),
        SimpleNamespace(id="job-2", title="Other title"),
        SimpleNamespace(id="job-1", title="Updated title"),
    ]

    unique_jobs, duplicate_count = deduplicate_fetched_jobs(jobs)

    assert [job.id for job in unique_jobs] == ["job-1", "job-2"]
    assert unique_jobs[0].title == "Updated title"
    assert duplicate_count == 1


def test_remote_ok_skips_incomplete_or_unsafe_listing():
    assert normalize_remote_ok_job({"id": 1, "position": "Engineer"}) is None
    assert normalize_remote_ok_job(
        {"id": 1, "position": "Engineer", "company": "Acme", "url": "javascript:alert(1)"}
    ) is None


def test_remote_ok_config_normalizes_and_validates_tags():
    connector = RemoteOkConnector()
    assert connector.normalize_config({"tags": "Python, api,python"}) == {"tags": ["python", "api"]}
    with pytest.raises(ValueError):
        connector.normalize_config({"tags": ["not a tag"]})
    with pytest.raises(ValueError):
        connector.normalize_config({"tags": "x" * 51})


def test_sync_failure_does_not_overwrite_last_success():
    connector = RemoteOkConnector()
    connector.status = ConnectorStatus(last_sync=123.0)
    connector.record_sync(success=False, error="offline")

    assert connector.status.last_sync == 123.0
    assert connector.status.last_attempt is not None
    assert connector.status.error == "offline"
    assert connector.status.retry_count == 1


def test_remote_ok_connector_is_registered():
    assert "remote_ok" in ConnectorFactory.list_registered()
    assert ConnectorFactory.get("remote_ok") is RemoteOkConnector


def test_parse_remote_ok_date_handles_invalid_input():
    assert parse_remote_ok_date("not-a-date") is None
    assert parse_remote_ok_date("2026-12-01T10:00:00Z").utcoffset().total_seconds() == 0


@pytest.mark.asyncio
async def test_remote_ok_fetch_uses_feed_and_tag_filter(monkeypatch):
    import app.services.connectors.remote_ok as remote_ok

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return [{"id": 5, "position": "Engineer", "company": "Acme", "url": "https://remoteok.com/remote-jobs/5"}]

    class FakeClient:
        def __init__(self, **kwargs):
            assert kwargs["timeout"] == 20.0

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, url, params=None):
            assert url == remote_ok.REMOTE_OK_API
            assert params == {"tags": "python,api"}
            return FakeResponse()

    monkeypatch.setattr(remote_ok.httpx, "AsyncClient", FakeClient)
    connector = RemoteOkConnector()
    await connector.connect()
    jobs, summary = await connector.fetch_opportunities(tags=["python", "api"])

    assert len(jobs) == 1
    assert summary == "Fetched 1 jobs from Remote OK."
    assert connector.status.last_sync is not None

from datetime import datetime
from xml.etree import ElementTree

import pytest

from app.services.connector import ConnectorFactory
from app.services.connectors.public_feeds import (
    JOBICY_API,
    WWR_CATEGORIES,
    JobicyConnector,
    WeWorkRemotelyConnector,
    _feed_cache,
    normalize_jobicy_job,
    normalize_wwr_item,
)


def test_jobicy_job_preserves_attribution_link_and_normalizes_data():
    job = normalize_jobicy_job({
        "id": 42,
        "jobTitle": "Python Engineer",
        "companyName": "Acme",
        "url": "https://jobicy.com/jobs/python-engineer",
        "jobGeo": "Worldwide",
        "jobType": ["Full-Time"],
        "jobDescription": "<p>Build APIs with Python and FastAPI</p>",
        "salaryMin": 90000,
        "salaryMax": 120000,
        "salaryCurrency": "USD",
        "pubDate": "2026-12-10T09:25:27+00:00",
        "expiryDate": None,
    })

    assert job is not None
    assert job.id == "42"
    assert job.required_skills == ["python", "fastapi", "api"]
    assert job.location == "Worldwide"
    assert job.employment_type == "full-time"
    assert job.salary_range == "90000–120000 USD"
    assert job.source_platform == "Jobicy"
    assert job.original_application_url == "https://jobicy.com/jobs/python-engineer"
    assert normalize_jobicy_job({"id": 1, "jobTitle": "Engineer", "companyName": "Acme", "url": "https://evil.example/job"}) is None


def test_we_work_remotely_rss_normalizes_company_and_remote_metadata():
    item = ElementTree.fromstring("""<item>
      <title>Cosella: Sales Closer</title>
      <region>Anywhere in the World</region><state>Texas</state><country>US</country>
      <category>Sales and Marketing</category><skills>Sales, CRM</skills><type>Full-Time</type>
      <description>&lt;p&gt;Manage a remote team&lt;/p&gt;</description>
      <pubDate>Wed, 09 Dec 2026 12:04:06 +0000</pubDate>
      <expires_at>Fri, 08 Jan 2027 12:04:03 +0000</expires_at>
      <guid>https://weworkremotely.com/remote-jobs/cosella-sales-closer</guid>
      <link>https://weworkremotely.com/remote-jobs/cosella-sales-closer</link>
    </item>""")

    job = normalize_wwr_item(item)
    assert job is not None
    assert job.company == "Cosella"
    assert job.title == "Sales Closer"
    assert job.work_mode == "remote"
    assert job.location == "Anywhere in the World, Texas, US"
    assert job.posted_date and datetime.fromisoformat(job.posted_date).year == 2026
    assert job.application_deadline and datetime.fromisoformat(job.application_deadline).year == 2027
    assert job.source_platform == "We Work Remotely"
    assert job.original_application_url.startswith("https://weworkremotely.com/")


def test_we_work_remotely_limits_extremely_long_remote_region_lists():
    region = ", ".join(f"Region {index}" for index in range(100))
    item = ElementTree.fromstring(f"""<item>
      <title>Example Company: Backend Engineer</title><region>{region}</region>
      <link>https://weworkremotely.com/remote-jobs/example-backend-engineer</link>
    </item>""")

    job = normalize_wwr_item(item)

    assert job is not None
    assert job.location == "Multiple locations"
    assert len(job.location) <= 255


def test_feed_connectors_register_and_validate_filters():
    assert ConnectorFactory.get("jobicy") is JobicyConnector
    assert ConnectorFactory.get("we_work_remotely") is WeWorkRemotelyConnector
    assert WWR_CATEGORIES["design"] == "remote-design-jobs"
    assert JobicyConnector().normalize_config({"search": "python"}) == {"category": "", "search": "python"}
    with pytest.raises(ValueError):
        WeWorkRemotelyConnector().normalize_config({"search": "x" * 101})


@pytest.mark.asyncio
async def test_jobicy_feed_is_cached_across_connector_instances(monkeypatch):
    import app.services.connectors.public_feeds as feeds

    _feed_cache.pop("jobicy", None)
    calls = []

    class FakeResponse:
        content = b"{}"

        def raise_for_status(self):
            return None

        def json(self):
            return {"success": True, "jobs": []}

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def get(self, url):
            calls.append(url)
            return FakeResponse()

    monkeypatch.setattr(feeds.httpx, "AsyncClient", FakeClient)
    connector = JobicyConnector()
    await connector.connect()
    first, _ = await connector.fetch_opportunities()
    second_connector = JobicyConnector()
    await second_connector.connect()
    second, _ = await second_connector.fetch_opportunities()

    assert first == second == []
    assert calls == [JOBICY_API]

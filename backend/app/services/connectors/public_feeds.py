import asyncio
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse
from xml.etree import ElementTree

import httpx

from app.services.connector import Connector, ConnectorFactory, FetchedOpportunity
from app.services.connectors.remote_ok import parse_remote_ok_date
from app.services.resume_parser import extract_skills

JOBICY_API = "https://jobicy.com/api/jobs?count=100"
WWR_FEED = "https://weworkremotely.com/remote-jobs.rss"
JOBICY_CACHE_SECONDS = 60 * 60  # Jobicy recommends hourly or slower feed refreshes.
WWR_CACHE_SECONDS = 60 * 60
_feed_cache: dict[str, tuple[float, Any]] = {}
_feed_cache_lock = asyncio.Lock()

WWR_CATEGORIES = {
    "support": "remote-customer-support-jobs",
    "product": "remote-product-jobs",
    "full-stack": "remote-full-stack-programming-jobs",
    "backend": "remote-back-end-programming-jobs",
    "frontend": "remote-front-end-programming-jobs",
    "programming": "remote-programming-jobs",
    "sales-marketing": "remote-sales-and-marketing-jobs",
    "management-finance": "remote-management-and-finance-jobs",
    "design": "remote-design-jobs",
    "devops": "remote-devops-sysadmin-jobs",
    "other": "all-other-remote-jobs",
}
WWR_CATEGORY_LABELS = {
    "support": "Customer Support", "product": "Product", "full-stack": "Full-Stack Programming",
    "backend": "Back-End Programming", "frontend": "Front-End Programming", "programming": "All Programming",
    "sales-marketing": "Sales and Marketing", "management-finance": "Management and Finance",
    "design": "Design", "devops": "Devops and Sysadmin", "other": "All Other",
}


class _PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        value = re.sub(r"\s+", " ", data).strip()
        if value:
            self.parts.append(value)


def html_to_text(value: str, limit: int = 20000) -> str:
    parser = _PlainText()
    parser.feed(value or "")
    return " ".join(parser.parts)[:limit]


def _feed_date(value: Any) -> datetime | None:
    if not value:
        return None
    parsed = parse_remote_ok_date(value)
    if parsed:
        return parsed
    try:
        parsed = parsedate_to_datetime(str(value))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed
    except (TypeError, ValueError, OverflowError):
        return None


async def _get_cached_feed(name: str, url: str, ttl: int) -> Any:
    now = time.monotonic()
    async with _feed_cache_lock:
        cached = _feed_cache.get(name)
        if cached and now - cached[0] < ttl:
            return cached[1]
        async with httpx.AsyncClient(timeout=25.0, headers={"User-Agent": "ApplyPilot AI job discovery (source-attributed)"}) as client:
            response = await client.get(url)
            response.raise_for_status()
            if len(response.content) > 5_000_000:
                raise ValueError("The job feed exceeded the 5 MB safety limit.")
            payload = response.json() if name == "jobicy" else response.text
        if name == "jobicy":
            if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
                raise ValueError("Jobicy returned an unexpected feed format.")
            payload = payload["jobs"]
        else:
            try:
                payload = ElementTree.fromstring(payload).findall("./channel/item")
            except ElementTree.ParseError as exc:
                raise ValueError("We Work Remotely returned invalid RSS XML.") from exc
        _feed_cache[name] = (time.monotonic(), payload)
        return payload


def normalize_jobicy_job(job: dict[str, Any]) -> FetchedOpportunity | None:
    job_id = job.get("id")
    title = str(job.get("jobTitle") or "").strip()
    company = str(job.get("companyName") or "").strip()
    url = str(job.get("url") or "").strip()
    if not job_id or not title or not company or urlparse(url).scheme != "https" or urlparse(url).hostname not in {"jobicy.com", "www.jobicy.com"}:
        return None
    description = html_to_text(str(job.get("jobDescription") or ""))
    skills = extract_skills(f"{title} {description}")
    job_type_value = job.get("jobType") or []
    if isinstance(job_type_value, list):
        job_type_value = job_type_value[0] if job_type_value else "unknown"
    salary = None
    if job.get("salaryMin") or job.get("salaryMax"):
        salary = f"{job.get('salaryMin') or '—'}–{job.get('salaryMax') or '—'} {job.get('salaryCurrency') or ''}".strip()
    return FetchedOpportunity(
        id=str(job_id), title=title, company=company, company_website=None,
        description=description or None, required_skills=skills or None, preferred_skills=None,
        education_requirements=None, experience_requirements=None,
        location=str(job.get("jobGeo") or "Remote").strip() or "Remote",
        work_mode="remote", employment_type=str(job_type_value).lower().replace("_", "-"), salary_range=salary,
        posted_date=job.get("pubDate"), last_verified_date=datetime.now(timezone.utc).isoformat(),
        application_deadline=job.get("expiryDate"), source_platform="Jobicy", original_application_url=url,
    )


def normalize_wwr_item(item: ElementTree.Element) -> FetchedOpportunity | None:
    fields = {element.tag.rsplit("}", 1)[-1]: element.text or "" for element in list(item)}
    title_line = fields.get("title", "").strip()
    if ": " in title_line:
        company, title = (part.strip() for part in title_line.split(": ", 1))
    else:
        company, title = "Company listed by WWR", title_line
    url = fields.get("link", "").strip()
    if urlparse(url).scheme != "https" or urlparse(url).hostname not in {"weworkremotely.com", "www.weworkremotely.com"} or not title:
        return None
    description = html_to_text(fields.get("description", ""))
    skills = [skill.strip() for skill in fields.get("skills", "").split(",") if skill.strip()]
    if not skills:
        skills = extract_skills(f"{title} {description}")
    region = fields.get("region", "").strip()
    locality = ", ".join(value for value in (fields.get("state", "").strip(), fields.get("country", "").strip()) if value)
    location = ", ".join(value for value in (region, locality) if value) or "Remote"
    if len(location) > 255:
        # WWR sometimes lists every eligible country in a single RSS field.
        # The listing itself is explicitly remote, so keep the display concise
        # instead of overflowing the database's bounded location column.
        location = "Multiple locations"
    posted = _feed_date(fields.get("pubDate"))
    deadline = _feed_date(fields.get("expires_at"))
    return FetchedOpportunity(
        id=fields.get("guid", "").strip() or url.split("?", 1)[0], title=title, company=company,
        company_website=None, description=description or None, required_skills=skills or None,
        preferred_skills=None, education_requirements=None, experience_requirements=None,
        location=location, work_mode="remote", employment_type=(fields.get("type") or "unknown").lower().replace("_", "-"),
        salary_range=None,
        posted_date=posted.isoformat() if posted else None,
        last_verified_date=datetime.now(timezone.utc).isoformat(),
        application_deadline=deadline.isoformat() if deadline else None,
        source_platform="We Work Remotely", original_application_url=url,
    )


class _CachedFeedConnector(Connector):
    cache_name: str
    cache_url: str
    cache_ttl: int

    async def connect(self, **credentials):
        self.status.is_connected = True
        self.status.is_authenticated = True
        return True, f"{self.display_name} public feed is ready."

    async def disconnect(self):
        self.status.is_connected = False
        self.status.is_authenticated = False
        return True, f"{self.display_name} disconnected."

    def normalize_config(self, user_input: dict[str, Any]) -> dict[str, Any]:
        category = str(user_input.get("category") or "").strip().lower()
        search = str(user_input.get("search") or "").strip()
        if len(category) > 80 or len(search) > 100:
            raise ValueError("Category or search filter is too long.")
        return {"category": category, "search": search}

    async def _items(self):
        return await _get_cached_feed(self.cache_name, self.cache_url, self.cache_ttl)


@ConnectorFactory.register("jobicy")
class JobicyConnector(_CachedFeedConnector):
    name = "jobicy"
    kind = "public"
    cache_name = "jobicy"
    cache_url = JOBICY_API
    cache_ttl = JOBICY_CACHE_SECONDS

    @property
    def display_name(self) -> str:
        return "Jobicy"

    async def fetch_opportunities(self, **filters):
        if not self.can_fetch():
            raise RuntimeError("Connect to Jobicy before fetching opportunities.")
        category = filters.get("category", "").casefold()
        search = filters.get("search", "").casefold()
        items = await self._items()
        jobs = []
        for item in items:
            if not isinstance(item, dict):
                continue
            categories = item.get("jobIndustry") or []
            categories = categories if isinstance(categories, list) else [categories]
            if category and not any(category in str(value).casefold() for value in categories):
                continue
            job = normalize_jobicy_job(item)
            if job and (not search or search in f"{job.title} {job.company} {job.description or ''}".casefold()):
                jobs.append(job)
        self.record_sync(success=True)
        return jobs, f"Fetched {len(jobs)} jobs from Jobicy (source link retained)."


@ConnectorFactory.register("we_work_remotely")
class WeWorkRemotelyConnector(_CachedFeedConnector):
    name = "we_work_remotely"
    kind = "public"
    cache_name = "we_work_remotely"
    cache_url = WWR_FEED
    cache_ttl = WWR_CACHE_SECONDS

    @property
    def display_name(self) -> str:
        return "We Work Remotely"

    def normalize_config(self, user_input: dict[str, Any]) -> dict[str, Any]:
        config = super().normalize_config(user_input)
        if config["category"] and config["category"] not in WWR_CATEGORIES:
            raise ValueError("Choose a supported We Work Remotely category.")
        return config

    async def fetch_opportunities(self, **filters):
        if not self.can_fetch():
            raise RuntimeError("Connect to We Work Remotely before fetching opportunities.")
        category_key = filters.get("category", "").casefold()
        if category_key and category_key not in WWR_CATEGORIES:
            raise ValueError("Choose a supported We Work Remotely category.")
        category_label = WWR_CATEGORY_LABELS.get(category_key)
        search = filters.get("search", "").casefold()
        items = await self._items()
        if category_label:
            items = [item for item in items if item.findtext("category", default="").casefold() == category_label.casefold()]
        jobs = [normalize_wwr_item(item) for item in items]
        jobs = [job for job in jobs if job is not None]
        if search:
            jobs = [job for job in jobs if search in f"{job.title} {job.company} {job.description or ''}".casefold()]
        self.record_sync(success=True)
        return jobs, f"Fetched {len(jobs)} jobs from We Work Remotely (source link retained)."

from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx

from app.services.connector import Connector, ConnectorFactory, FetchedOpportunity


REMOTE_OK_API = "https://remoteok.com/api"


def parse_remote_ok_date(value: Any) -> Optional[datetime]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


def normalize_remote_ok_job(job: Dict[str, Any]) -> Optional[FetchedOpportunity]:
    """Convert a Remote OK feed row into ApplyPilot's connector contract."""
    job_id = job.get("id")
    title = str(job.get("position") or job.get("title") or "").strip()
    company = str(job.get("company") or "").strip()
    url = str(job.get("url") or "").strip()
    host = urlparse(url).hostname
    if not job_id or not title or not company or host not in {"remoteok.com", "www.remoteok.com"}:
        return None

    tags = job.get("tags") or []
    if isinstance(tags, str):
        tags = [tag.strip() for tag in tags.split(",")]
    skills = [str(tag).strip() for tag in tags if str(tag).strip()]
    location = str(job.get("location") or "Remote").strip() or "Remote"
    salary_min, salary_max = job.get("salary_min"), job.get("salary_max")
    salary = None
    if salary_min or salary_max:
        salary = f"{salary_min or '—'}–{salary_max or '—'} {job.get('salary_currency') or ''}".strip()

    return FetchedOpportunity(
        id=str(job_id),
        title=title,
        company=company,
        company_website=job.get("company_url"),
        description=job.get("description"),
        required_skills=skills or None,
        preferred_skills=None,
        education_requirements=None,
        experience_requirements=None,
        location=location,
        work_mode="remote",
        employment_type=str(job.get("employment_type") or "full-time").lower().replace("_", "-"),
        salary_range=salary,
        posted_date=job.get("date"),
        last_verified_date=datetime.now(timezone.utc).isoformat(),
        application_deadline=None,
        source_platform="Remote OK",
        original_application_url=url,
    )


@ConnectorFactory.register("remote_ok")
class RemoteOkConnector(Connector):
    name = "remote_ok"
    kind = "public"

    @property
    def display_name(self) -> str:
        return "Remote OK"

    async def connect(self, **credentials) -> Tuple[bool, str]:
        self.status.is_connected = True
        self.status.is_authenticated = True
        return True, "Remote OK public feed is ready."

    async def disconnect(self) -> Tuple[bool, str]:
        self.status.is_connected = False
        self.status.is_authenticated = False
        return True, "Remote OK disconnected."

    async def fetch_opportunities(self, **filters) -> Tuple[List[FetchedOpportunity], str]:
        if not self.can_fetch():
            raise RuntimeError("Connect to Remote OK before fetching opportunities.")

        tags = filters.get("tags", [])
        params = {"tags": ",".join(tags)} if tags else None
        async with httpx.AsyncClient(timeout=20.0, headers={"User-Agent": "ApplyPilot AI job discovery"}) as client:
            response = await client.get(REMOTE_OK_API, params=params)
            response.raise_for_status()
            payload = response.json()

        if not isinstance(payload, list):
            raise ValueError("Remote OK returned an unexpected feed format.")
        jobs = [normalize_remote_ok_job(row) for row in payload if isinstance(row, dict)]
        normalized = [job for job in jobs if job is not None]
        self.record_sync(success=True)
        return normalized, f"Fetched {len(normalized)} jobs from Remote OK."

    def normalize_config(self, user_input: Dict[str, Any]) -> Dict[str, Any]:
        raw_tags = user_input.get("tags", [])
        if isinstance(raw_tags, str):
            raw_tags = raw_tags.split(",")
        if not isinstance(raw_tags, list):
            raise ValueError("tags must be a comma-separated string or list.")
        tags = []
        for tag in raw_tags:
            cleaned = str(tag).strip().lower()
            if not cleaned:
                continue
            if len(cleaned) > 50 or not re.fullmatch(r"[a-z0-9+#.-]+", cleaned):
                raise ValueError("Tags may contain letters, numbers, and the +, #, . or - characters.")
            if cleaned not in tags:
                tags.append(cleaned)
        return {"tags": tags}

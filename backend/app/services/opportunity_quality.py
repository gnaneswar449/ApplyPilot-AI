from datetime import datetime, timedelta, timezone
import re
from typing import Optional


FRESHNESS_WINDOW = timedelta(days=7)


def freshness_status(last_verified_at: Optional[datetime], now: Optional[datetime] = None) -> str:
    if last_verified_at is None:
        return "unknown"
    reference = now or datetime.now(timezone.utc)
    if last_verified_at.tzinfo is None:
        last_verified_at = last_verified_at.replace(tzinfo=timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    return "fresh" if reference - last_verified_at <= FRESHNESS_WINDOW else "stale"


def normalize_identity_part(value: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (value or "").strip()).casefold()


def is_same_listing(
    first: tuple[Optional[str], Optional[str], Optional[str]],
    second: tuple[Optional[str], Optional[str], Optional[str]],
) -> bool:
    """Compare normalized title, company, and location for cross-source duplicates."""
    normalized_first = listing_identity(*first)
    normalized_second = listing_identity(*second)
    return normalized_first is not None and normalized_first == normalized_second


def listing_identity(
    title: Optional[str], company: Optional[str], location: Optional[str]
) -> Optional[tuple[str, str, str]]:
    identity = (
        normalize_identity_part(title),
        normalize_identity_part(company),
        normalize_identity_part(location),
    )
    return identity if all(identity) else None

from datetime import datetime, timedelta, timezone

from app.services.opportunity_quality import freshness_status, is_same_listing, normalize_identity_part


def test_freshness_is_calculated_from_last_verification():
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)

    assert freshness_status(None, now) == "unknown"
    assert freshness_status(now - timedelta(days=7), now) == "fresh"
    assert freshness_status(now - timedelta(days=8), now) == "stale"


def test_freshness_accepts_naive_database_timestamps_as_utc():
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    verified = datetime(2026, 12, 9)

    assert freshness_status(verified, now) == "fresh"


def test_duplicate_identity_normalizes_case_and_whitespace():
    assert normalize_identity_part("  Senior   Data Engineer ") == "senior data engineer"
    assert is_same_listing(
        ("Senior Data Engineer", "Acme Inc.", "Remote / USA"),
        (" senior  data engineer ", "ACME INC.", "remote / usa"),
    )
    assert not is_same_listing(("Engineer", "Acme", "Remote"), ("Engineer", "Acme", "London"))
    assert not is_same_listing(("Engineer", "", "Remote"), ("Engineer", "", "Remote"))

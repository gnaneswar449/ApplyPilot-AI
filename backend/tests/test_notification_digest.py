from datetime import date, datetime, timezone

from app.services.notification_digest import build_digest_email, deadline_stage, digest_summary


def test_deadline_stage_only_reminds_at_three_days_and_one_day():
    today = date(2026, 12, 10)
    assert deadline_stage(datetime(2026, 12, 11, tzinfo=timezone.utc), today) == ("one_day", 1)
    assert deadline_stage(datetime(2026, 12, 13, tzinfo=timezone.utc), today) == ("three_day", 3)
    assert deadline_stage(datetime(2026, 12, 12, tzinfo=timezone.utc), today) is None


def test_digest_summary_handles_singular_plural_and_empty_groups():
    summary = digest_summary(
        [{"title": "Engineer"}],
        [{"title": "Designer"}, {"title": "PM"}],
        [{"title": "Engineer at Acme"}],
    )
    assert summary == "Your daily job-search digest: 1 new job opportunity, 2 upcoming application deadlines, 1 application update."
    assert digest_summary([], [], []) == "No new job-search activity today."
    assert "2 email job alerts to review" in digest_summary([], [], [], [{}, {}])


def test_digest_email_includes_links_and_application_status():
    body = build_digest_email(
        "Ada Lovelace",
        "Your daily job-search digest.",
        [{"title": "Platform Engineer", "company": "Acme", "url": "https://jobs.example/1"}],
        [],
        [{"title": "Designer at Studio", "company": "Studio", "status": "interview"}],
    )
    assert "Hello Ada Lovelace," in body
    assert "https://jobs.example/1" in body
    assert "interview" in body
    assert "Upcoming deadlines" not in body

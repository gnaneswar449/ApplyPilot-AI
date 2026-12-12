import json
from pathlib import Path

import pytest

from build_vercel import migration_environment, run_production_migrations


def test_vercel_agent_cycle_has_daily_schedule_and_hobby_duration():
    config = json.loads((Path(__file__).parents[1] / "vercel.json").read_text())

    assert config["functions"]["index.py"]["maxDuration"] == 300
    assert config["crons"] == [
        {"path": "/api/v1/automation/agent-cycle", "schedule": "0 3 * * *"}
    ]


def test_migrations_use_neon_direct_url_without_mutating_runtime_url():
    environment = {
        "DATABASE_URL": "postgresql://user:secret@ep-example-pooler.us-east-2.aws.neon.tech/app",
        "DATABASE_URL_UNPOOLED": "postgresql://user:secret@ep-example.us-east-2.aws.neon.tech/app",
    }

    migration_env = migration_environment(environment)

    assert migration_env["DATABASE_URL"] == environment["DATABASE_URL_UNPOOLED"]
    assert environment["DATABASE_URL"].endswith("-pooler.us-east-2.aws.neon.tech/app")


def test_migrations_reject_neon_pooler_when_direct_url_is_missing():
    with pytest.raises(RuntimeError, match="DATABASE_URL_UNPOOLED is required"):
        migration_environment(
            {"DATABASE_URL": "postgresql://user:secret@ep-example-pooler.us-east-2.aws.neon.tech/app"}
        )


def test_migrations_keep_non_pooled_database_url():
    direct_url = "postgresql://user:secret@db.example.com/app"

    assert migration_environment({"DATABASE_URL": direct_url})["DATABASE_URL"] == direct_url


def test_production_migration_uses_direct_url(monkeypatch):
    calls = []
    monkeypatch.setattr("build_vercel.subprocess.run", lambda *args, **kwargs: calls.append((args, kwargs)))
    environment = {
        "VERCEL_ENV": "production",
        "RUN_MIGRATIONS": "true",
        "DATABASE_URL": "postgresql://user:secret@ep-example-pooler.us-east-2.aws.neon.tech/app",
        "DATABASE_URL_UNPOOLED": "postgresql://user:secret@ep-example.us-east-2.aws.neon.tech/app",
    }

    assert run_production_migrations(environment)
    assert len(calls) == 1
    assert calls[0][1]["env"]["DATABASE_URL"] == environment["DATABASE_URL_UNPOOLED"]


def test_non_production_build_skips_migrations(monkeypatch):
    monkeypatch.setattr("build_vercel.subprocess.run", lambda *_args, **_kwargs: pytest.fail("unexpected migration"))

    assert not run_production_migrations({"VERCEL_ENV": "preview", "RUN_MIGRATIONS": "true"})

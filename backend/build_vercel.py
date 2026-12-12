"""Run database migrations only for an explicitly configured production build."""

import os
from pathlib import Path
import subprocess
import sys
from collections.abc import Mapping


def migration_environment(environment: Mapping[str, str] | None = None) -> dict[str, str]:
    """Use Neon's direct endpoint for Alembic while runtime keeps the pooler URL."""
    result = dict(os.environ if environment is None else environment)
    direct_url = result.get("DATABASE_URL_UNPOOLED", "").strip()
    runtime_url = result.get("DATABASE_URL", "")

    if direct_url:
        result["DATABASE_URL"] = direct_url
    elif "-pooler." in runtime_url.casefold():
        raise RuntimeError(
            "DATABASE_URL_UNPOOLED is required for migrations when DATABASE_URL uses Neon's pooler"
        )
    return result


def run_production_migrations(environment: Mapping[str, str] | None = None) -> bool:
    """Run migrations only on production builds when explicitly enabled."""
    source = os.environ if environment is None else environment
    if source.get("VERCEL_ENV") != "production" or source.get("RUN_MIGRATIONS", "").casefold() != "true":
        print("Skipping Vercel database migrations for this deployment environment.")
        return False

    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=Path(__file__).resolve().parent,
        env=migration_environment(source),
        check=True,
    )
    return True


if __name__ == "__main__":
    run_production_migrations()

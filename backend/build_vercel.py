"""Run database migrations only for an explicitly configured production build."""

import os
from pathlib import Path
import subprocess
import sys


if os.getenv("VERCEL_ENV") == "production" and os.getenv("RUN_MIGRATIONS", "").casefold() == "true":
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=Path(__file__).resolve().parent,
        check=True,
    )
else:
    print("Skipping Vercel database migrations for this deployment environment.")

"""Run the ApplyPilot discovery and notification cycle on a daily interval."""
import asyncio
from datetime import datetime, timezone

from app.core.config import settings
from app.tasks.agent_cycle import run_agent_cycle


async def serve() -> None:
    interval_seconds = max(1, settings.agent_cycle_interval_hours) * 3600
    while True:
        started = datetime.now(timezone.utc)
        try:
            print(f"ApplyPilot agent cycle started at {started.isoformat()}")
            result = await run_agent_cycle()
            print(f"ApplyPilot agent cycle completed: {result}")
        except Exception as exc:  # keep the scheduler alive and retry next interval
            print(f"ApplyPilot agent cycle failed: {exc}")
        await asyncio.sleep(interval_seconds)


def main() -> None:
    asyncio.run(serve())


if __name__ == "__main__":
    main()

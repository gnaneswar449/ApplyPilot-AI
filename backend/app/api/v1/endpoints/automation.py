import hmac
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status

from app.core.config import settings
from app.tasks.agent_cycle import run_agent_cycle

router = APIRouter()


@router.get("/agent-cycle", include_in_schema=False)
async def scheduled_agent_cycle(
    authorization: Annotated[str | None, Header()] = None,
):
    if not settings.cron_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Scheduled discovery is not configured",
        )

    expected = f"Bearer {settings.cron_secret}"
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid scheduler authorization")

    return await run_agent_cycle()

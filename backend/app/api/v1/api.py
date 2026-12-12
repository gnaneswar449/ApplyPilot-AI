from fastapi import APIRouter

from app.api.v1.endpoints import (
    applications,
    auth,
    automation,
    connectors,
    email_integrations,
    insights,
    notifications,
    opportunities,
    resumes,
    users,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(resumes.router, prefix="/resumes", tags=["resumes"])
api_router.include_router(connectors.router, prefix="/connectors", tags=["connectors"])
api_router.include_router(opportunities.router, prefix="/opportunities", tags=["opportunities"])
api_router.include_router(applications.router, prefix="/applications", tags=["applications"])
api_router.include_router(email_integrations.router, prefix="/integrations/email", tags=["email integrations"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(insights.router, prefix="/insights", tags=["career intelligence"])
api_router.include_router(automation.router, prefix="/automation", tags=["automation"])

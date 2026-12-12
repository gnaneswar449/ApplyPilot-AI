from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import cors_origins_for, settings
from app.api.v1.api import api_router


app = FastAPI(
    title=settings.app_name,
    debug=settings.app_debug,
    version="0.1.0",
    description="ApplyPilot AI — Automated Job Discovery, Resume Intelligence & Application Agent",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins_for(settings.app_env, settings.frontend_url),
    allow_origin_regex=settings.cors_origin_regex or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "service": settings.app_name, "env": settings.app_env}


@app.get("/", tags=["health"])
async def root():
    return {
        "name": settings.app_name,
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }


app.include_router(api_router, prefix="/api/v1")

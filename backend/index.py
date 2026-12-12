"""Vercel Python runtime entrypoint for the ApplyPilot FastAPI service."""

from app.main import app

__all__ = ["app"]

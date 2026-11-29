"""Serve the interactive LinguaOS Web App PWA shell on /app and root redirect."""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, RedirectResponse

router = APIRouter(tags=["webapp"])

_STANDALONE_HTML_PATH = Path(__file__).resolve().parents[3] / "linguaos_webapp.html"


@router.get("/", include_in_schema=False)
async def root_redirect() -> RedirectResponse:
    return RedirectResponse(url="/app")


@router.get("/app", response_class=HTMLResponse)
async def serve_webapp() -> HTMLResponse:
    html = _STANDALONE_HTML_PATH.read_text(encoding="utf-8")
    return HTMLResponse(content=html)

"""Single-origin authenticated deployment. Local research entry points stay separate."""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

import accounts
from football_service import lifespan
from web_api import app as scouting, profiles


@asynccontextmanager
async def startup(app):
    await asyncio.to_thread(accounts.initialize)
    await asyncio.to_thread(profiles)
    async with lifespan(app):
        yield


app = FastAPI(lifespan=startup, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(accounts.router)


@app.middleware("http")
async def protect(request: Request, call_next):
    path = request.url.path
    if request.method not in ("GET", "HEAD") and request.headers.get("x-scout") != "1":
        return JSONResponse({"detail": "Forbidden"}, 403)
    if path not in {"/", "/health", "/auth/me", "/auth/login", "/auth/logout", "/auth/favorite"} and not path.startswith("/assets/"):
        if not await run_in_threadpool(accounts.identity, request):
            return JSONResponse({"detail": "Connexion requise"}, 401)
    response = await call_next(request)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; object-src 'none'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' https: data:; base-uri 'none'"
    )
    return response


@app.get("/")
def index():
    return FileResponse("dist/index.html")


app.mount("/assets", StaticFiles(directory="dist/assets"))
app.mount("/", scouting)

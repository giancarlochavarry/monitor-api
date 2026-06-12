from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.database import init_db
from app.routers import auth, devices, monitoring, whatsapp, alerts, dashboard, device_extras, extended, social, streaming, cloud, loader


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="Monitor API - Employee Monitoring System",
    description="API para monitoreo de dispositivos corporativos Android",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(devices.router)
app.include_router(monitoring.router)
app.include_router(whatsapp.router)
app.include_router(alerts.router)
app.include_router(dashboard.router)
app.include_router(device_extras.router)
app.include_router(extended.router)
app.include_router(social.router)
app.include_router(streaming.router)
app.include_router(cloud.router)
app.include_router(loader.router)

# ─── Dashboard UI (Next.js static export) ──────────────────────
ui_dir = Path(__file__).parent / "static"

# Mount Next.js _next assets
app.mount("/_next", StaticFiles(directory=str(ui_dir / "_next")), name="next_assets")

# Mount uploaded media
app.mount("/static", StaticFiles(directory=str(ui_dir)), name="static")

# Create upload dirs
for sub in ("camera", "audio"):
    (ui_dir / sub).mkdir(exist_ok=True)

# ─── Static pages served from ui_dir ─────────────────────────
# We use a middleware to intercept non-API, non-static requests and serve HTML.
# This avoids FastAPI route ordering issues with mounts.

UI_PATHS = {
    "/": "index.html",
    "/login": "login.html",
    "/dashboard": "dashboard.html",
    "/dashboard/alerts": "dashboard/alerts.html",
    "/dashboard/apps": "dashboard/apps.html",
    "/dashboard/audio": "dashboard/audio.html",
    "/dashboard/battery": "dashboard/battery.html",
    "/dashboard/browser": "dashboard/browser.html",
    "/dashboard/calls": "dashboard/calls.html",
    "/dashboard/camera": "dashboard/camera.html",
    "/dashboard/camera-remote": "dashboard/camera-remote.html",
    "/dashboard/commands": "dashboard/commands.html",
    "/dashboard/device-info": "dashboard/device-info.html",
    "/dashboard/gps": "dashboard/gps.html",
    "/dashboard/keylogs": "dashboard/keylogs.html",
    "/dashboard/screen-time": "dashboard/screen-time.html",
    "/dashboard/screenshots": "dashboard/screenshots.html",
    "/dashboard/settings": "dashboard/settings.html",
    "/dashboard/whatsapp": "dashboard/whatsapp.html",
    "/dashboard/sms": "sms.html",
    "/dashboard/social": "social.html",
    "/dashboard/contacts-list": "contacts.html",
    "/dashboard/calendar": "calendar.html",
    "/dashboard/wifi": "wifi.html",
    "/dashboard/email": "email.html",
}


@app.middleware("http")
async def ui_middleware(request, call_next):
    path = request.url.path

    # Let API routes and mounts pass through
    if path.startswith("/api/") or path.startswith("/_next/") or path.startswith("/static/") or path == "/health":
        return await call_next(request)

    # Serve UI pages (check both Next.js static and static-old)
    if path in UI_PATHS:
        html_path = ui_dir / UI_PATHS[path]
        if html_path.exists():
            return FileResponse(str(html_path))
        # Check static-old for new pages
        old_path = ui_dir.parent / "static-old" / UI_PATHS[path]
        if old_path.exists():
            return FileResponse(str(old_path))
        # fallback 404
        not_found = ui_dir / "404.html"
        if not_found.exists():
            return FileResponse(str(not_found), status_code=404)

    # Fall through to normal routing
    return await call_next(request)


@app.get("/health")
async def health():
    return {"status": "healthy"}

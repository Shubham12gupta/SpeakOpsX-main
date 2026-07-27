"""
SpeakOpsX REST API — V5 Final
Voice-driven DevOps + Cloud Platform
"""

import os
import sys
import pathlib
import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from api.routes.voice_ws import router as voice_ws_router

# ── PATH FIX ──────────────────────────────────────────
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# ── INTERNAL IMPORTS ───────────────────────────────────
from config.schema import load_and_validate
from audit.logger import get_logger

# ── V3 ROUTES ─────────────────────────────────────────
from api.routes.execute import router as execute_router
from api.routes.status import router as status_router
from api.routes.audit import router as audit_router
from api.routes.config import router as config_router
from api.routes.voice_ws import router as voice_ws_router

# ── V4 ROUTES ─────────────────────────────────────────
from api.routes.incident import router as incident_router
from api.routes.watch import router as watch_router
from api.routes.plugins import router as plugins_router

# ── V5 ROUTES ─────────────────────────────────────────
from api.routes.users import router as users_router
from api.routes.teams import router as teams_router

# from api.routes.billing   import router as billing_router
from api.routes.analytics import router as analytics_router


# ═══════════════════════════════════════════════════════
# LIFESPAN
# ═══════════════════════════════════════════════════════
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("\n🚀  SpeakOpsX API v5 starting...\n")

    # config
    try:
        config = load_and_validate()
        app.state.config = config
        print(f"✅  Config    — {config.meta.project_name} v{config.meta.version}")
        print(f"✅  Envs      — {list(config.environments.keys())}")
    except Exception as e:
        print(f"⚠️   Config    — {e}")
        app.state.config = None

    # audit logger
    app.state.logger = get_logger()
    app.state.start_time = datetime.datetime.now(datetime.timezone.utc)

    # V4 watcher
    try:
        from watch.monitor import K8sWatcher

        watcher = K8sWatcher(
            config=app.state.config,
            namespace="default",
            interval_sec=int(os.environ.get("WATCHER_INTERVAL", 30)),
        )
        watcher.start()
        app.state.watcher = watcher
        print(f"✅  Watcher   — started ({watcher.interval}s interval)")
    except Exception as e:
        print(f"⚠️   Watcher   — {e}")
        app.state.watcher = None

    # V4 plugins
    try:
        from plugins.registry import PluginRegistry

        registry = PluginRegistry()
        loaded = registry.discover("plugins")
        app.state.plugin_registry = registry
        print(f"✅  Plugins   — {loaded} plugin(s) loaded")
    except Exception as e:
        print(f"⚠️   Plugins   — {e}")
        app.state.plugin_registry = None

    # V5 auto responder
    try:
        from incident.responder import AutoResponder

        responder = AutoResponder(config=app.state.config, dry_run=True)
        app.state.responder = responder
        print(f"✅  Responder — ready (dry_run=True)")
    except Exception as e:
        print(f"⚠️   Responder — {e}")
        app.state.responder = None

    print("\n✅  API ready  — http://localhost:8000")
    print("✅  Docs       — http://localhost:8000/docs")
    print("✅  Web UI     — http://localhost:8000/ui\n")

    yield

    print("\n🛑  Shutting down...")
    if getattr(app.state, "watcher", None):
        app.state.watcher.stop()


# ═══════════════════════════════════════════════════════
# APP
# ═══════════════════════════════════════════════════════
app = FastAPI(
    title="SpeakOpsX API",
    description="Voice-Driven DevOps Orchestration — V5 Cloud Platform",
    version="5.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)


# ═══════════════════════════════════════════════════════
# MIDDLEWARE
# ═══════════════════════════════════════════════════════
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = datetime.datetime.now()
    response = await call_next(request)
    ms = (datetime.datetime.now() - start).total_seconds() * 1000
    skip = ["/docs", "/openapi", "/redoc", "/health"]
    if not any(request.url.path.startswith(s) for s in skip):
        print(
            f"  {request.method:<6} {request.url.path:<48} {response.status_code} ({ms:.0f}ms)"
        )
    return response


# ═══════════════════════════════════════════════════════
# ROUTERS
# ═══════════════════════════════════════════════════════
app.include_router(execute_router, prefix="/api", tags=["Execute"])
app.include_router(status_router, prefix="/api", tags=["Status"])
app.include_router(audit_router, prefix="/api", tags=["Audit"])
app.include_router(config_router, prefix="/api", tags=["Config"])
app.include_router(voice_ws_router, prefix="/api", tags=["Voice"])
app.include_router(incident_router, prefix="/api", tags=["Incident"])
app.include_router(watch_router, prefix="/api", tags=["Watch"])
app.include_router(plugins_router, prefix="/api", tags=["Plugins"])
app.include_router(users_router, prefix="/api", tags=["Auth"])
app.include_router(teams_router, prefix="/api", tags=["Teams"])
# app.include_router(billing_router,   prefix="/api", tags=["Billing"])
app.include_router(analytics_router, prefix="/api", tags=["Analytics"])


# ═══════════════════════════════════════════════════════
# STATIC — Web UI
# ═══════════════════════════════════════════════════════
web_dir = ROOT / "web"
if web_dir.exists():
    app.mount("/ui", StaticFiles(directory=str(web_dir), html=True), name="web")


# ═══════════════════════════════════════════════════════
# ROOT
# ═══════════════════════════════════════════════════════
@app.get("/", tags=["Root"], include_in_schema=False)
async def root():
    return {
        "product": "SpeakOpsX",
        "version": "5.0.0",
        "tagline": "Talk to your infrastructure. It listens.",
        "docs": "/docs",
        "ui": "/ui",
        "github": "https://github.com/shubham12gupta/SpeakOpsX",
    }


@app.get("/health", tags=["Root"])
async def health(request: Request):
    uptime = None
    if hasattr(request.app.state, "start_time"):
        delta = (
            datetime.datetime.now(datetime.timezone.utc) - request.app.state.start_time
        )
        uptime = str(delta).split(".")[0]

    watcher = getattr(request.app.state, "watcher", None)
    plugins = getattr(request.app.state, "plugin_registry", None)
    responder = getattr(request.app.state, "responder", None)

    return {
        "status": "healthy",
        "version": "5.0.0",
        "uptime": uptime,
        "config_loaded": request.app.state.config is not None,
        "watcher_running": watcher.running if watcher else False,
        "plugins_loaded": len(plugins) if plugins else 0,
        "responder_active": responder is not None,
    }


# ═══════════════════════════════════════════════════════
# ERROR HANDLERS
# ═══════════════════════════════════════════════════════
@app.exception_handler(404)
async def not_found(request: Request, exc):
    return JSONResponse(
        status_code=404,
        content={"error": "Not found", "path": str(request.url.path), "docs": "/docs"},
    )


@app.exception_handler(500)
async def server_error(request: Request, exc):
    return JSONResponse(status_code=500, content={"error": "Internal server error"})


# ═══════════════════════════════════════════════════════
# ENTRY POINT
# ═══════════════════════════════════════════════════════
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8000)),
        reload=True,
        log_level="warning",
    )

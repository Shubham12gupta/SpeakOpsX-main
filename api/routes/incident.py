"""
SpeakOpsX V4 — Incident Routes
GET  /api/incident/diagnose   — full diagnosis
GET  /api/incident/health     — quick health check
GET  /api/incident/alerts     — active alerts from watcher
POST /api/incident/resolve    — resolve an alert
"""
import sys
import pathlib
from fastapi import APIRouter, Request, Depends, Query, HTTPException

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.middleware.auth import get_api_key

router = APIRouter()


# ═══════════════════════════════════════════════════════
# GET /api/incident/diagnose
# ═══════════════════════════════════════════════════════
@router.get("/incident/diagnose")
async def diagnose(
    namespace : str = Query("default"),
    request   : Request = None,
    api_key   : str = Depends(get_api_key),
):
    config = request.app.state.config
    if not config:
        raise HTTPException(status_code=503, detail="Config not loaded")

    try:
        from incident.engine import IncidentEngine
        engine = IncidentEngine(config)
        result = engine.diagnose(namespace=namespace)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════
# GET /api/incident/health
# ═══════════════════════════════════════════════════════
@router.get("/incident/health")
async def quick_health(
    namespace : str = Query("default"),
    request   : Request = None,
    api_key   : str = Depends(get_api_key),
):
    config = request.app.state.config
    if not config:
        raise HTTPException(status_code=503, detail="Config not loaded")

    try:
        from incident.engine import IncidentEngine
        engine = IncidentEngine(config)
        result = engine.quick_health(namespace=namespace)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════
# GET /api/incident/alerts
# ═══════════════════════════════════════════════════════
@router.get("/incident/alerts")
async def get_alerts(
    limit          : int  = Query(20),
    unresolved_only: bool = Query(False),
    request        : Request = None,
    api_key        : str = Depends(get_api_key),
):
    watcher = getattr(request.app.state, "watcher", None)
    if not watcher:
        return {"alerts": [], "total": 0, "watcher_running": False}

    alerts = watcher.get_alerts(limit=limit, unresolved_only=unresolved_only)
    return {
        "alerts"        : alerts,
        "total"         : len(alerts),
        "watcher_running": watcher.running,
    }


# ═══════════════════════════════════════════════════════
# POST /api/incident/resolve/{alert_id}
# ═══════════════════════════════════════════════════════
@router.post("/incident/resolve/{alert_id}")
async def resolve_alert(
    alert_id: str,
    request : Request,
    api_key : str = Depends(get_api_key),
):
    watcher = getattr(request.app.state, "watcher", None)
    if not watcher:
        raise HTTPException(status_code=503, detail="Watcher not running")

    resolved = watcher.resolve_alert(alert_id)
    return {"success": resolved, "alert_id": alert_id}

"""
SpeakOpsX V4 — Plugin Routes
GET  /api/plugins          — list all plugins
GET  /api/plugins/{name}   — plugin info
POST /api/plugins/{name}/execute — execute plugin operation
GET  /api/plugins/health   — all plugins health check
"""
import sys
import pathlib
from fastapi import APIRouter, Request, Depends, HTTPException
from pydantic import BaseModel
from typing import Dict, Any

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.middleware.auth import get_api_key

router = APIRouter()


class PluginExecuteRequest(BaseModel):
    operation: str
    params   : Dict[str, Any] = {}


# ═══════════════════════════════════════════════════════
# GET /api/plugins
# ═══════════════════════════════════════════════════════
@router.get("/plugins")
async def list_plugins(
    request : Request,
    api_key : str = Depends(get_api_key),
):
    registry = getattr(request.app.state, "plugin_registry", None)
    if not registry:
        return {"plugins": [], "total": 0}

    return {
        "plugins": registry.list_plugins(),
        "total"  : len(registry),
    }


# ═══════════════════════════════════════════════════════
# GET /api/plugins/health
# ═══════════════════════════════════════════════════════
@router.get("/plugins/health")
async def plugins_health(
    request : Request,
    api_key : str = Depends(get_api_key),
):
    registry = getattr(request.app.state, "plugin_registry", None)
    if not registry:
        return {"health": {}}

    return {"health": registry.health_check_all()}


# ═══════════════════════════════════════════════════════
# GET /api/plugins/{name}
# ═══════════════════════════════════════════════════════
@router.get("/plugins/{name}")
async def get_plugin(
    name    : str,
    request : Request,
    api_key : str = Depends(get_api_key),
):
    registry = getattr(request.app.state, "plugin_registry", None)
    if not registry:
        raise HTTPException(status_code=503, detail="Plugin registry not initialized")

    plugin = registry.get(name)
    if not plugin:
        raise HTTPException(status_code=404, detail=f"Plugin '{name}' not found")

    return plugin.info()


# ═══════════════════════════════════════════════════════
# POST /api/plugins/{name}/execute
# ═══════════════════════════════════════════════════════
@router.post("/plugins/{name}/execute")
async def execute_plugin(
    name    : str,
    body    : PluginExecuteRequest,
    request : Request,
    api_key : str = Depends(get_api_key),
):
    registry = getattr(request.app.state, "plugin_registry", None)
    if not registry:
        raise HTTPException(status_code=503, detail="Plugin registry not initialized")

    result = registry.execute(name, body.operation, body.params)

    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Plugin execution failed"))

    return result

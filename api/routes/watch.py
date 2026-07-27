"""
SpeakOpsX V4 — WebSocket Monitor Route
Real-time streaming of cluster events to Web UI
GET  /api/watch/status   — current watcher status
GET  /api/watch/alerts   — active alerts
WS   /api/watch/stream   — WebSocket real-time stream
"""

import sys
import json
import asyncio
import pathlib
import datetime
from typing import Optional
from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect, Depends, Query

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.middleware.auth import get_api_key

router = APIRouter()


# ═══════════════════════════════════════════════════════
# CONNECTION MANAGER
# ═══════════════════════════════════════════════════════
class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, data: dict):
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


# ═══════════════════════════════════════════════════════
# GET /api/watch/status
# ═══════════════════════════════════════════════════════
@router.get("/watch/status")
async def watch_status(
    request: Request,
    api_key: str = Depends(get_api_key),
):
    watcher = getattr(request.app.state, "watcher", None)
    if not watcher:
        return {"running": False, "message": "Watcher not initialized"}
    return watcher.get_status()


# ═══════════════════════════════════════════════════════
# GET /api/watch/alerts
# ═══════════════════════════════════════════════════════
@router.get("/watch/alerts")
async def get_alerts(
    limit: int = Query(20),
    unresolved_only: bool = Query(False),
    request: Request = None,
    api_key: str = Depends(get_api_key),
):
    watcher = getattr(request.app.state, "watcher", None)
    if not watcher:
        return {"alerts": [], "total": 0}

    alerts = watcher.get_alerts(limit=limit, unresolved_only=unresolved_only)
    return {"alerts": alerts, "total": len(alerts)}


# ═══════════════════════════════════════════════════════
# POST /api/watch/resolve/{alert_id}
# ═══════════════════════════════════════════════════════
@router.post("/watch/resolve/{alert_id}")
async def resolve_alert(
    alert_id: str,
    request: Request,
    api_key: str = Depends(get_api_key),
):
    watcher = getattr(request.app.state, "watcher", None)
    if not watcher:
        return {"success": False, "error": "Watcher not running"}

    resolved = watcher.resolve_alert(alert_id)
    return {"success": resolved, "alert_id": alert_id}


# ═══════════════════════════════════════════════════════
# WS /api/watch/stream
# ═══════════════════════════════════════════════════════
@router.websocket("/watch/stream")
async def watch_stream(websocket: WebSocket, request: Request = None):
    await manager.connect(websocket)

    try:
        # send initial state
        app = websocket.app if hasattr(websocket, "app") else None
        watcher = getattr(app.state if app else None, "watcher", None)

        await websocket.send_json(
            {
                "type": "connected",
                "message": "SpeakOpsX real-time stream connected",
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
        )

        if watcher:
            await websocket.send_json(
                {
                    "type": "status",
                    "data": watcher.get_status(),
                }
            )
            alerts = watcher.get_alerts(limit=5, unresolved_only=True)
            if alerts:
                await websocket.send_json(
                    {
                        "type": "alerts",
                        "data": alerts,
                    }
                )

        # keep alive + listen
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=25)
                msg = json.loads(data)

                if msg.get("type") == "ping":
                    await websocket.send_json(
                        {
                            "type": "pong",
                            "timestamp": datetime.datetime.now(
                                datetime.timezone.utc
                            ).isoformat(),
                        }
                    )

                elif msg.get("type") == "get_alerts":
                    if watcher:
                        alerts = watcher.get_alerts(limit=20)
                        await websocket.send_json({"type": "alerts", "data": alerts})

            except asyncio.TimeoutError:
                # heartbeat
                await websocket.send_json(
                    {
                        "type": "heartbeat",
                        "timestamp": datetime.datetime.now(
                            datetime.timezone.utc
                        ).isoformat(),
                    }
                )

    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ═══════════════════════════════════════════════════════
# BROADCAST HELPER — called by watcher callbacks
# ═══════════════════════════════════════════════════════
async def broadcast_alert(alert_dict: dict):
    await manager.broadcast(
        {
            "type": "alert",
            "data": alert_dict,
        }
    )

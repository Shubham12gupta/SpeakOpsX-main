"""
SpeakOpsX — Audit Routes
GET /api/audit        — command history
GET /api/audit/stats  — statistics
"""
import sys
import pathlib
from typing import Optional
from fastapi import APIRouter, Request, Depends, Query

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.models.response import AuditResponse, AuditEntry
from api.middleware.auth import get_api_key

router = APIRouter()


# ── GET /api/audit ───────────────────────────────────
@router.get("/audit", response_model=AuditResponse)
async def get_audit(
    last         : int           = Query(20,    description="Number of entries"),
    environment  : Optional[str] = Query(None,  description="Filter by environment"),
    operation    : Optional[str] = Query(None,  description="Filter by operation"),
    user_role    : Optional[str] = Query(None,  description="Filter by role"),
    success_only : bool          = Query(False,  description="Only successful commands"),
    request      : Request       = None,
    api_key      : str           = Depends(get_api_key),
):
    logger  = request.app.state.logger
    entries = logger.read(
        last         = last,
        environment  = environment,
        operation    = operation,
        user_role    = user_role,
        success_only = success_only,
    )

    audit_entries = [
        AuditEntry(
            request_id    = e.get("request_id"),
            timestamp     = e.get("timestamp"),
            operation     = e.get("operation"),
            connector     = e.get("connector"),
            environment   = e.get("environment"),
            user_role     = e.get("user_role"),
            success       = e.get("success"),
            risk_level    = e.get("risk_level"),
            result_summary= e.get("result_summary"),
        )
        for e in entries
    ]

    return AuditResponse(entries=audit_entries, total=len(audit_entries))


# ── GET /api/audit/stats ─────────────────────────────
@router.get("/audit/stats")
async def get_audit_stats(
    request : Request,
    api_key : str = Depends(get_api_key),
):
    return request.app.state.logger.get_stats()

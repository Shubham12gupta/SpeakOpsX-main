"""
SpeakOpsX V5 — Analytics Routes
GET /api/analytics/dashboard  — full dashboard data
GET /api/analytics/overview   — summary stats
GET /api/analytics/trends     — command trends by day
GET /api/analytics/operations — top operations
GET /api/analytics/risks      — risk distribution
"""
import sys
import pathlib
from fastapi import APIRouter, Request, Depends, Query

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.middleware.auth       import get_api_key
from cloud.dashboard.analytics import Analytics

router    = APIRouter()
analytics = Analytics()


@router.get("/analytics/dashboard")
async def dashboard(
    days   : int = Query(30),
    api_key: str = Depends(get_api_key),
):
    return analytics.dashboard(days=days)


@router.get("/analytics/overview")
async def overview(
    days   : int = Query(30),
    api_key: str = Depends(get_api_key),
):
    return analytics.overview(days=days)


@router.get("/analytics/trends")
async def trends(
    days   : int = Query(14),
    api_key: str = Depends(get_api_key),
):
    return analytics.command_trends(days=days)


@router.get("/analytics/operations")
async def top_operations(
    days   : int = Query(30),
    limit  : int = Query(10),
    api_key: str = Depends(get_api_key),
):
    return {"operations": analytics.top_operations(days=days, limit=limit)}


@router.get("/analytics/risks")
async def risk_distribution(
    days   : int = Query(30),
    api_key: str = Depends(get_api_key),
):
    return {"risks": analytics.risk_distribution(days=days)}


@router.get("/analytics/environments")
async def env_breakdown(
    days   : int = Query(30),
    api_key: str = Depends(get_api_key),
):
    return {"environments": analytics.env_breakdown(days=days)}
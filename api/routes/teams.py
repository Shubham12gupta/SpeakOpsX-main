"""
SpeakOpsX V5 — Teams Routes
POST /api/teams              — create team
GET  /api/teams              — list my teams
GET  /api/teams/{id}         — get team
DELETE /api/teams/{id}       — delete team
POST /api/teams/{id}/members — add member
DELETE /api/teams/{id}/members/{uid} — remove member
GET  /api/teams/{id}/members — list members
"""

import sys
import pathlib
from fastapi import APIRouter, Request, HTTPException, Depends
from pydantic import BaseModel

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.middleware.auth import get_api_key
from cloud.teams.manager import TeamManager
from cloud.auth.permissions import CloudRole

router = APIRouter()
manager = TeamManager()


class CreateTeamRequest(BaseModel):
    name: str
    plan: str = "free"


class AddMemberRequest(BaseModel):
    user_id: str
    role: str = "member"


@router.post("/teams")
async def create_team(
    body: CreateTeamRequest, request: Request, api_key: str = Depends(get_api_key)
):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user_id = "anonymous"
    if token:
        from cloud.auth.jwt import verify_access_token

        payload = verify_access_token(token)
        if payload:
            user_id = payload.get("sub", "anonymous")

    team = manager.create_team(name=body.name, owner_id=user_id, plan=body.plan)
    return {"success": True, "team": team}


@router.get("/teams")
async def list_teams(request: Request, api_key: str = Depends(get_api_key)):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user_id = None
    if token:
        from cloud.auth.jwt import verify_access_token

        payload = verify_access_token(token)
        if payload:
            user_id = payload.get("sub")

    if user_id:
        teams = manager.get_user_teams(user_id)
    else:
        teams = manager.list_teams()

    return {"teams": teams, "total": len(teams)}


@router.get("/teams/{team_id}")
async def get_team(team_id: str, api_key: str = Depends(get_api_key)):
    team = manager.get_team(team_id)
    if not team:
        raise HTTPException(status_code=404, detail=f"Team '{team_id}' not found")
    members = manager.get_members(team_id)
    return {"team": team, "members": members}


@router.delete("/teams/{team_id}")
async def delete_team(team_id: str, api_key: str = Depends(get_api_key)):
    success = manager.delete_team(team_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Team '{team_id}' not found")
    return {"success": True, "team_id": team_id}


@router.get("/teams/{team_id}/members")
async def list_members(team_id: str, api_key: str = Depends(get_api_key)):
    team = manager.get_team(team_id)
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    members = manager.get_members(team_id)
    return {"members": members, "total": len(members)}


@router.post("/teams/{team_id}/members")
async def add_member(
    team_id: str, body: AddMemberRequest, api_key: str = Depends(get_api_key)
):
    try:
        role = CloudRole(body.role)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid role: {body.role}")

    success = manager.add_member(team_id, body.user_id, role)
    if not success:
        raise HTTPException(status_code=404, detail="Team not found")
    return {
        "success": True,
        "team_id": team_id,
        "user_id": body.user_id,
        "role": body.role,
    }


@router.delete("/teams/{team_id}/members/{user_id}")
async def remove_member(
    team_id: str, user_id: str, api_key: str = Depends(get_api_key)
):
    success = manager.remove_member(team_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Member not found")
    return {"success": True, "team_id": team_id, "user_id": user_id}

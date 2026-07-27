"""
SpeakOpsX V5 — Team Manager
Handles team creation, membership, invitations
"""

import uuid
import datetime
import pathlib
import json
from typing import Dict, List, Optional
from cloud.auth.permissions import CloudRole, Plan

TEAMS_FILE = pathlib.Path.home() / ".speakopsx" / "cloud" / "teams.json"


class TeamManager:

    def __init__(self):
        TEAMS_FILE.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self) -> Dict:
        if TEAMS_FILE.exists():
            try:
                return json.loads(TEAMS_FILE.read_text())
            except Exception:
                pass
        return {"teams": {}, "users": {}, "memberships": {}}

    def _save(self):
        TEAMS_FILE.write_text(json.dumps(self._data, indent=2))

    # ───────────────────────────────────────────────────
    # TEAM CRUD
    # ───────────────────────────────────────────────────
    def create_team(self, name: str, owner_id: str, plan: str = "free") -> Dict:
        team_id = str(uuid.uuid4())[:8]
        team = {
            "id": team_id,
            "name": name,
            "plan": plan,
            "owner_id": owner_id,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }
        self._data["teams"][team_id] = team

        # add owner as member
        self._add_membership(team_id, owner_id, CloudRole.OWNER)
        self._save()
        return team

    def get_team(self, team_id: str) -> Optional[Dict]:
        return self._data["teams"].get(team_id)

    def list_teams(self) -> List[Dict]:
        return list(self._data["teams"].values())

    def delete_team(self, team_id: str) -> bool:
        if team_id in self._data["teams"]:
            del self._data["teams"][team_id]
            self._data["memberships"] = {
                k: v
                for k, v in self._data["memberships"].items()
                if v.get("team_id") != team_id
            }
            self._save()
            return True
        return False

    # ───────────────────────────────────────────────────
    # MEMBERS
    # ───────────────────────────────────────────────────
    def _add_membership(self, team_id: str, user_id: str, role: CloudRole):
        key = f"{team_id}:{user_id}"
        self._data["memberships"][key] = {
            "team_id": team_id,
            "user_id": user_id,
            "role": role.value,
            "joined_at": datetime.datetime.utcnow().isoformat(),
        }

    def add_member(
        self, team_id: str, user_id: str, role: CloudRole = CloudRole.MEMBER
    ) -> bool:
        if team_id not in self._data["teams"]:
            return False
        self._add_membership(team_id, user_id, role)
        self._save()
        return True

    def remove_member(self, team_id: str, user_id: str) -> bool:
        key = f"{team_id}:{user_id}"
        if key in self._data["memberships"]:
            del self._data["memberships"][key]
            self._save()
            return True
        return False

    def get_members(self, team_id: str) -> List[Dict]:
        return [
            m for m in self._data["memberships"].values() if m["team_id"] == team_id
        ]

    def get_user_role(self, team_id: str, user_id: str) -> Optional[str]:
        key = f"{team_id}:{user_id}"
        m = self._data["memberships"].get(key)
        return m["role"] if m else None

    def get_user_teams(self, user_id: str) -> List[Dict]:
        team_ids = [
            m["team_id"]
            for m in self._data["memberships"].values()
            if m["user_id"] == user_id
        ]
        return [
            self._data["teams"][tid] for tid in team_ids if tid in self._data["teams"]
        ]

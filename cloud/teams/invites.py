"""
SpeakOpsX V5 — Team Invitations
"""

import uuid
import datetime
import pathlib
import json
from typing import Dict, List, Optional

INVITES_FILE = pathlib.Path.home() / ".speakopsx" / "cloud" / "invites.json"


class InviteManager:

    def __init__(self):
        INVITES_FILE.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self) -> Dict:
        if INVITES_FILE.exists():
            try:
                return json.loads(INVITES_FILE.read_text())
            except Exception:
                pass
        return {"invites": {}}

    def _save(self):
        INVITES_FILE.write_text(json.dumps(self._data, indent=2))

    def create_invite(
        self, team_id: str, email: str, role: str = "member", invited_by: str = ""
    ) -> Dict:
        token = str(uuid.uuid4())
        invite = {
            "token": token,
            "team_id": team_id,
            "email": email,
            "role": role,
            "invited_by": invited_by,
            "created_at": datetime.datetime.utcnow().isoformat(),
            "expires_at": (
                datetime.datetime.utcnow() + datetime.timedelta(days=7)
            ).isoformat(),
            "accepted": False,
        }
        self._data["invites"][token] = invite
        self._save()
        return invite

    def get_invite(self, token: str) -> Optional[Dict]:
        return self._data["invites"].get(token)

    def accept_invite(self, token: str) -> Optional[Dict]:
        invite = self._data["invites"].get(token)
        if not invite:
            return None
        expires = datetime.datetime.fromisoformat(invite["expires_at"])
        if datetime.datetime.utcnow() > expires:
            return None
        invite["accepted"] = True
        self._save()
        return invite

    def list_team_invites(self, team_id: str) -> List[Dict]:
        return [i for i in self._data["invites"].values() if i["team_id"] == team_id]

    def revoke_invite(self, token: str) -> bool:
        if token in self._data["invites"]:
            del self._data["invites"][token]
            self._save()
            return True
        return False

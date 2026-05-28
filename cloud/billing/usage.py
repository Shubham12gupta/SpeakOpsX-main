"""
SpeakOpsX V5 — Usage Tracking
Detailed usage analytics per team
"""
import pathlib
import json
import datetime
from typing import Dict, List

USAGE_FILE = pathlib.Path.home() / ".speakopsx" / "cloud" / "usage.json"


class UsageTracker:

    def __init__(self):
        USAGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self) -> Dict:
        if USAGE_FILE.exists():
            try:
                return json.loads(USAGE_FILE.read_text())
            except Exception:
                pass
        return {"usage": {}}

    def _save(self):
        USAGE_FILE.write_text(json.dumps(self._data, indent=2))

    # ───────────────────────────────────────────────────
    # TRACK
    # ───────────────────────────────────────────────────
    def track(self, team_id: str, operation: str, connector: str, user_id: str = ""):
        now   = datetime.datetime.utcnow()
        day   = now.date().isoformat()
        month = now.strftime("%Y-%m")

        key = f"{team_id}:{day}"
        if key not in self._data["usage"]:
            self._data["usage"][key] = {
                "team_id"   : team_id,
                "date"      : day,
                "month"     : month,
                "total"     : 0,
                "operations": {},
                "connectors": {},
                "users"     : {},
            }

        entry = self._data["usage"][key]
        entry["total"] += 1
        entry["operations"][operation]  = entry["operations"].get(operation, 0) + 1
        entry["connectors"][connector]  = entry["connectors"].get(connector, 0) + 1
        if user_id:
            entry["users"][user_id] = entry["users"].get(user_id, 0) + 1

        self._save()

    # ───────────────────────────────────────────────────
    # GET DAILY USAGE
    # ───────────────────────────────────────────────────
    def get_daily(self, team_id: str, days: int = 30) -> List[Dict]:
        today  = datetime.date.today()
        result = []

        for i in range(days):
            day = (today - datetime.timedelta(days=i)).isoformat()
            key = f"{team_id}:{day}"
            if key in self._data["usage"]:
                result.append(self._data["usage"][key])
            else:
                result.append({"team_id": team_id, "date": day, "total": 0})

        return list(reversed(result))

    # ───────────────────────────────────────────────────
    # GET MONTHLY USAGE
    # ───────────────────────────────────────────────────
    def get_monthly(self, team_id: str) -> Dict:
        month   = datetime.datetime.utcnow().strftime("%Y-%m")
        total   = 0
        ops     = {}
        conns   = {}

        for key, entry in self._data["usage"].items():
            if entry.get("team_id") == team_id and entry.get("month") == month:
                total += entry.get("total", 0)
                for op, cnt in entry.get("operations", {}).items():
                    ops[op] = ops.get(op, 0) + cnt
                for cn, cnt in entry.get("connectors", {}).items():
                    conns[cn] = conns.get(cn, 0) + cnt

        return {
            "team_id"   : team_id,
            "month"     : month,
            "total"     : total,
            "operations": ops,
            "connectors": conns,
        }

    # ───────────────────────────────────────────────────
    # GET TODAY
    # ───────────────────────────────────────────────────
    def get_today(self, team_id: str) -> Dict:
        day = datetime.date.today().isoformat()
        key = f"{team_id}:{day}"
        return self._data["usage"].get(key, {"team_id": team_id, "date": day, "total": 0})

"""
SpeakOpsX V5 — Billing Plans
Free / Pro / Enterprise tier management
"""
import pathlib
import json
import datetime
from typing import Dict, Optional
from cloud.auth.permissions import Plan, PLAN_LIMITS


BILLING_FILE = pathlib.Path.home() / ".speakopsx" / "cloud" / "billing.json"


class BillingManager:

    def __init__(self):
        BILLING_FILE.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _load(self) -> Dict:
        if BILLING_FILE.exists():
            try:
                return json.loads(BILLING_FILE.read_text())
            except Exception:
                pass
        return {"subscriptions": {}, "usage": {}}

    def _save(self):
        BILLING_FILE.write_text(json.dumps(self._data, indent=2))

    # ───────────────────────────────────────────────────
    # SUBSCRIPTION
    # ───────────────────────────────────────────────────
    def get_plan(self, team_id: str) -> str:
        sub = self._data["subscriptions"].get(team_id, {})
        return sub.get("plan", Plan.FREE)

    def set_plan(self, team_id: str, plan: str) -> Dict:
        self._data["subscriptions"][team_id] = {
            "plan"      : plan,
            "updated_at": datetime.datetime.utcnow().isoformat(),
        }
        self._save()
        return self._data["subscriptions"][team_id]

    def get_limits(self, team_id: str) -> Dict:
        plan = self.get_plan(team_id)
        return PLAN_LIMITS.get(plan, PLAN_LIMITS[Plan.FREE])

    # ───────────────────────────────────────────────────
    # USAGE TRACKING
    # ───────────────────────────────────────────────────
    def track_command(self, team_id: str):
        today = datetime.date.today().isoformat()
        key   = f"{team_id}:{today}"
        self._data["usage"][key] = self._data["usage"].get(key, 0) + 1
        self._save()

    def get_usage(self, team_id: str, days: int = 30) -> Dict:
        usage  = {}
        today  = datetime.date.today()
        for i in range(days):
            day = (today - datetime.timedelta(days=i)).isoformat()
            key = f"{team_id}:{day}"
            usage[day] = self._data["usage"].get(key, 0)
        return {
            "team_id"     : team_id,
            "period_days" : days,
            "usage_by_day": usage,
            "total"       : sum(usage.values()),
        }

    def check_limit(self, team_id: str) -> Dict:
        limits = self.get_limits(team_id)
        plan   = self.get_plan(team_id)
        limit  = limits.get("voice_commands", 50)

        today = datetime.date.today().isoformat()
        key   = f"{team_id}:{today}"
        used  = self._data["usage"].get(key, 0)

        return {
            "plan"          : plan,
            "daily_limit"   : limit,
            "used_today"    : used,
            "remaining"     : max(0, limit - used) if limit != -1 else -1,
            "limit_reached" : limit != -1 and used >= limit,
        }

    def get_all_plans(self) -> Dict:
        return {
            plan: {
                "name"   : plan,
                "limits" : limits,
                "price"  : {
                    "free"      : "$0/month",
                    "pro"       : "$29/month",
                    "enterprise": "Contact sales",
                }.get(plan, "—")
            }
            for plan, limits in PLAN_LIMITS.items()
        }

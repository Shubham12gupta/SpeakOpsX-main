"""
SpeakOpsX V5 — Analytics Dashboard
Usage analytics, command trends, team activity
"""
import pathlib
import json
import datetime
from typing import Dict, List, Optional
from collections import defaultdict


AUDIT_PATH = pathlib.Path.home() / ".speakopsx" / "audit" / "commands.jsonl"


class Analytics:

    def __init__(self):
        self.audit_path = AUDIT_PATH

    def _load_entries(self, days: int = 30) -> List[Dict]:
        if not self.audit_path.exists():
            return []

        cutoff  = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
        entries = []

        with open(self.audit_path, "r") as f:
            for line in f:
                try:
                    e = json.loads(line.strip())
                    ts = e.get("timestamp", "")
                    if ts:
                        dt = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
                        if dt >= cutoff:
                            entries.append(e)
                except Exception:
                    continue

        return entries

    # ───────────────────────────────────────────────────
    # OVERVIEW
    # ───────────────────────────────────────────────────
    def overview(self, days: int = 30) -> Dict:
        entries = self._load_entries(days)

        total     = len(entries)
        success   = sum(1 for e in entries if e.get("success") is True)
        failed    = sum(1 for e in entries if e.get("success") is False)
        blocked   = sum(1 for e in entries if not e.get("approved"))
        dry_runs  = sum(1 for e in entries if e.get("dry_run"))

        success_rate = round((success / total * 100), 1) if total else 0

        return {
            "period_days" : days,
            "total"       : total,
            "success"     : success,
            "failed"      : failed,
            "blocked"     : blocked,
            "dry_runs"    : dry_runs,
            "success_rate": success_rate,
        }

    # ───────────────────────────────────────────────────
    # COMMAND TRENDS — by day
    # ───────────────────────────────────────────────────
    def command_trends(self, days: int = 14) -> Dict:
        entries   = self._load_entries(days)
        by_day    = defaultdict(int)

        for e in entries:
            ts = e.get("timestamp", "")
            if ts:
                day = ts[:10]
                by_day[day] += 1

        today = datetime.date.today()
        trend = {}
        for i in range(days):
            day = (today - datetime.timedelta(days=i)).isoformat()
            trend[day] = by_day.get(day, 0)

        return {
            "days" : days,
            "trend": dict(sorted(trend.items())),
        }

    # ───────────────────────────────────────────────────
    # TOP OPERATIONS
    # ───────────────────────────────────────────────────
    def top_operations(self, days: int = 30, limit: int = 10) -> List[Dict]:
        entries = self._load_entries(days)
        counts  = defaultdict(int)

        for e in entries:
            op = e.get("operation", "unknown")
            counts[op] += 1

        sorted_ops = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        return [{"operation": op, "count": count} for op, count in sorted_ops[:limit]]

    # ───────────────────────────────────────────────────
    # TOP USERS
    # ───────────────────────────────────────────────────
    def top_users(self, days: int = 30) -> List[Dict]:
        entries = self._load_entries(days)
        counts  = defaultdict(int)

        for e in entries:
            role = e.get("user_role", "unknown")
            counts[role] += 1

        return [{"role": r, "count": c} for r, c in sorted(counts.items(), key=lambda x: -x[1])]

    # ───────────────────────────────────────────────────
    # ENVIRONMENT BREAKDOWN
    # ───────────────────────────────────────────────────
    def env_breakdown(self, days: int = 30) -> Dict:
        entries = self._load_entries(days)
        counts  = defaultdict(int)

        for e in entries:
            env = e.get("environment", "unknown")
            counts[env] += 1

        return dict(counts)

    # ───────────────────────────────────────────────────
    # RISK DISTRIBUTION
    # ───────────────────────────────────────────────────
    def risk_distribution(self, days: int = 30) -> Dict:
        entries = self._load_entries(days)
        counts  = defaultdict(int)

        for e in entries:
            risk = e.get("risk_level", "unknown")
            counts[risk] += 1

        return dict(counts)

    # ───────────────────────────────────────────────────
    # FULL DASHBOARD DATA
    # ───────────────────────────────────────────────────
    def dashboard(self, days: int = 30) -> Dict:
        return {
            "overview"         : self.overview(days),
            "command_trends"   : self.command_trends(days),
            "top_operations"   : self.top_operations(days),
            "top_users"        : self.top_users(days),
            "env_breakdown"    : self.env_breakdown(days),
            "risk_distribution": self.risk_distribution(days),
            "generated_at"     : datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

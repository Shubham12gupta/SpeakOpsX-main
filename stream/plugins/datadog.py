"""
SpeakOpsX V5 — Datadog Plugin
Voice-control Datadog metrics, monitors and dashboards
"""

import os
import requests
from typing import Dict, Any, List

import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from plugins.base import BasePlugin


class DatadogPlugin(BasePlugin):

    name = "datadog"
    version = "1.0.0"
    description = "Datadog metrics, monitors and dashboards via voice"
    author = "SpeakOpsX Community"

    def __init__(self):
        self.api_key = os.environ.get("DATADOG_API_KEY", "")
        self.app_key = os.environ.get("DATADOG_APP_KEY", "")
        self.site = os.environ.get("DATADOG_SITE", "datadoghq.com")
        self.base = f"https://api.{self.site}/api/v1"
        self.session = None

    # ───────────────────────────────────────────────────
    def connect(self) -> bool:
        if not self.api_key:
            raise ConnectionError("DATADOG_API_KEY not set")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "DD-API-KEY": self.api_key,
                "DD-APPLICATION-KEY": self.app_key,
                "Content-Type": "application/json",
            }
        )
        return True

    def health_check(self) -> bool:
        try:
            r = self.session.get(f"{self.base}/validate", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def supported_operations(self) -> List[str]:
        return [
            "get_metrics",
            "get_monitors",
            "get_dashboards",
            "get_alerts",
            "mute_monitor",
            "unmute_monitor",
        ]

    # ───────────────────────────────────────────────────
    def execute(self, operation: str, params: Dict) -> Dict:
        routes = {
            "get_metrics": self.get_metrics,
            "get_monitors": self.get_monitors,
            "get_dashboards": self.get_dashboards,
            "get_alerts": self.get_alerts,
            "mute_monitor": self.mute_monitor,
            "unmute_monitor": self.unmute_monitor,
        }
        handler = routes.get(operation)
        if not handler:
            return self.err(operation, f"Unknown operation: {operation}")
        try:
            return handler(params)
        except Exception as e:
            return self.err(operation, str(e))

    # ───────────────────────────────────────────────────
    def get_metrics(self, params: Dict) -> Dict:
        query = params.get("query", "avg:system.cpu.user{*}")
        from_ts = params.get("from", int(__import__("time").time()) - 3600)
        to_ts = params.get("to", int(__import__("time").time()))

        r = self.session.get(
            f"{self.base}/query",
            params={"query": query, "from": from_ts, "to": to_ts},
            timeout=10,
        )
        if r.status_code != 200:
            return self.err("get_metrics", f"Datadog returned {r.status_code}")

        series = r.json().get("series", [])
        summary = f"{len(series)} metric series returned for query: {query}"
        return self.ok("get_metrics", {"series": series, "query": query}, summary)

    def get_monitors(self, params: Dict) -> Dict:
        r = self.session.get(f"{self.base}/monitor", timeout=10)
        if r.status_code != 200:
            return self.err("get_monitors", f"Datadog returned {r.status_code}")

        monitors = r.json()
        alerting = [m for m in monitors if m.get("overall_state") == "Alert"]
        summary = f"{len(monitors)} monitors — {len(alerting)} alerting"
        return self.ok(
            "get_monitors", {"monitors": monitors, "alerting": alerting}, summary
        )

    def get_dashboards(self, params: Dict) -> Dict:
        r = self.session.get(f"{self.base}/dashboard", timeout=10)
        if r.status_code != 200:
            return self.err("get_dashboards", f"Datadog returned {r.status_code}")

        dashes = r.json().get("dashboards", [])
        summary = f"{len(dashes)} dashboards available"
        return self.ok("get_dashboards", {"dashboards": dashes}, summary)

    def get_alerts(self, params: Dict) -> Dict:
        r = self.session.get(
            f"{self.base}/monitor",
            params={"monitor_tags": params.get("tags", "")},
            timeout=10,
        )
        if r.status_code != 200:
            return self.err("get_alerts", f"Datadog returned {r.status_code}")

        monitors = r.json()
        alerting = [m for m in monitors if m.get("overall_state") in ["Alert", "Warn"]]

        if not alerting:
            summary = "No active alerts in Datadog"
        else:
            summary = f"{len(alerting)} active alert(s) in Datadog"

        return self.ok(
            "get_alerts", {"alerts": alerting, "total": len(alerting)}, summary
        )

    def mute_monitor(self, params: Dict) -> Dict:
        monitor_id = params.get("monitor_id")
        if not monitor_id:
            return self.err("mute_monitor", "monitor_id is required")

        r = self.session.post(
            f"{self.base}/monitor/{monitor_id}/mute", json={}, timeout=10
        )
        if r.status_code == 200:
            return self.ok(
                "mute_monitor",
                {"monitor_id": monitor_id},
                f"Monitor {monitor_id} muted",
            )
        return self.err("mute_monitor", f"Datadog returned {r.status_code}")

    def unmute_monitor(self, params: Dict) -> Dict:
        monitor_id = params.get("monitor_id")
        if not monitor_id:
            return self.err("unmute_monitor", "monitor_id is required")

        r = self.session.post(
            f"{self.base}/monitor/{monitor_id}/unmute", json={}, timeout=10
        )
        if r.status_code == 200:
            return self.ok(
                "unmute_monitor",
                {"monitor_id": monitor_id},
                f"Monitor {monitor_id} unmuted",
            )
        return self.err("unmute_monitor", f"Datadog returned {r.status_code}")

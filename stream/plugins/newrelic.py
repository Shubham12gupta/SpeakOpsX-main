"""
SpeakOpsX V5 — New Relic Plugin
Voice-control New Relic alerts, metrics and deployments
"""

import os
import requests
from typing import Dict, List

import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from plugins.base import BasePlugin


class NewRelicPlugin(BasePlugin):

    name = "newrelic"
    version = "1.0.0"
    description = "New Relic alerts, metrics and deployments via voice"
    author = "SpeakOpsX Community"

    def __init__(self):
        self.api_key = os.environ.get("NEWRELIC_API_KEY", "")
        self.account_id = os.environ.get("NEWRELIC_ACCOUNT_ID", "")
        self.base = "https://api.newrelic.com/v2"
        self.session = None

    def connect(self) -> bool:
        if not self.api_key:
            raise ConnectionError("NEWRELIC_API_KEY not set")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-Api-Key": self.api_key,
                "Content-Type": "application/json",
            }
        )
        return True

    def health_check(self) -> bool:
        try:
            r = self.session.get(f"{self.base}/applications.json", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def supported_operations(self) -> List[str]:
        return [
            "get_alerts",
            "get_applications",
            "get_metrics",
            "create_deployment",
            "get_deployments",
        ]

    def execute(self, operation: str, params: Dict) -> Dict:
        routes = {
            "get_alerts": self.get_alerts,
            "get_applications": self.get_applications,
            "get_metrics": self.get_metrics,
            "create_deployment": self.create_deployment,
            "get_deployments": self.get_deployments,
        }
        handler = routes.get(operation)
        if not handler:
            return self.err(operation, f"Unknown operation: {operation}")
        try:
            return handler(params)
        except Exception as e:
            return self.err(operation, str(e))

    def get_alerts(self, params: Dict) -> Dict:
        r = self.session.get(
            f"{self.base}/alerts_violations.json",
            params={"only_open": True},
            timeout=10,
        )
        if r.status_code != 200:
            return self.err("get_alerts", f"New Relic returned {r.status_code}")

        violations = r.json().get("violations", [])
        summary = (
            f"{len(violations)} open alert violation(s)"
            if violations
            else "No active alerts"
        )
        return self.ok(
            "get_alerts", {"violations": violations, "total": len(violations)}, summary
        )

    def get_applications(self, params: Dict) -> Dict:
        r = self.session.get(f"{self.base}/applications.json", timeout=10)
        if r.status_code != 200:
            return self.err("get_applications", f"New Relic returned {r.status_code}")

        apps = r.json().get("applications", [])
        healthy = sum(1 for a in apps if a.get("health_status") == "green")
        summary = f"{len(apps)} applications — {healthy} healthy"

        return self.ok(
            "get_applications",
            {
                "applications": [
                    {
                        "id": a["id"],
                        "name": a["name"],
                        "health_status": a.get("health_status"),
                        "reporting": a.get("reporting"),
                    }
                    for a in apps
                ]
            },
            summary,
        )

    def get_metrics(self, params: Dict) -> Dict:
        app_id = params.get("app_id")
        metric_name = params.get("metric", "HttpDispatcher")

        if not app_id:
            return self.err("get_metrics", "app_id is required")

        r = self.session.get(
            f"{self.base}/applications/{app_id}/metrics/data.json",
            params={
                "names[]": metric_name,
                "summarize": True,
            },
            timeout=10,
        )
        if r.status_code != 200:
            return self.err("get_metrics", f"New Relic returned {r.status_code}")

        data = r.json().get("metric_data", {})
        summary = f"Metrics for app {app_id}: {metric_name}"
        return self.ok("get_metrics", data, summary)

    def create_deployment(self, params: Dict) -> Dict:
        app_id = params.get("app_id")
        revision = params.get("revision", "unknown")
        desc = params.get("description", "Deployed via SpeakOpsX")

        if not app_id:
            return self.err("create_deployment", "app_id is required")

        payload = {
            "deployment": {
                "revision": revision,
                "description": desc,
                "user": "SpeakOpsX",
            }
        }
        r = self.session.post(
            f"{self.base}/applications/{app_id}/deployments.json",
            json=payload,
            timeout=10,
        )
        if r.status_code == 201:
            dep = r.json().get("deployment", {})
            return self.ok(
                "create_deployment", dep, f"Deployment recorded for app {app_id}"
            )
        return self.err("create_deployment", f"New Relic returned {r.status_code}")

    def get_deployments(self, params: Dict) -> Dict:
        app_id = params.get("app_id")
        if not app_id:
            return self.err("get_deployments", "app_id is required")

        r = self.session.get(
            f"{self.base}/applications/{app_id}/deployments.json", timeout=10
        )
        if r.status_code != 200:
            return self.err("get_deployments", f"New Relic returned {r.status_code}")

        deps = r.json().get("deployments", [])
        summary = f"{len(deps)} deployments for app {app_id}"
        return self.ok("get_deployments", {"deployments": deps}, summary)

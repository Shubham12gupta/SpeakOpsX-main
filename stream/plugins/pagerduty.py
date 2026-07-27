"""
SpeakOpsX V5 — PagerDuty Plugin
Manage incidents, escalations and on-call schedules
"""

import os
import requests
from typing import Dict, List

import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from plugins.base import BasePlugin


class PagerDutyPlugin(BasePlugin):

    name = "pagerduty"
    version = "1.0.0"
    description = "Manage PagerDuty incidents and on-call schedules via voice"
    author = "SpeakOpsX Community"

    def __init__(self):
        self.token = os.environ.get("PAGERDUTY_TOKEN", "")
        self.base = "https://api.pagerduty.com"
        self.email = os.environ.get("PAGERDUTY_EMAIL", "")
        self.session = None

    def connect(self) -> bool:
        if not self.token:
            raise ConnectionError("PAGERDUTY_TOKEN not set")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Token token={self.token}",
                "Accept": "application/vnd.pagerduty+json;version=2",
                "Content-Type": "application/json",
                "From": self.email,
            }
        )
        return True

    def health_check(self) -> bool:
        try:
            r = self.session.get(f"{self.base}/abilities", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def supported_operations(self) -> List[str]:
        return [
            "get_incidents",
            "get_oncall",
            "create_incident",
            "acknowledge_incident",
            "resolve_incident",
        ]

    def execute(self, operation: str, params: Dict) -> Dict:
        routes = {
            "get_incidents": self.get_incidents,
            "get_oncall": self.get_oncall,
            "create_incident": self.create_incident,
            "acknowledge_incident": self.acknowledge_incident,
            "resolve_incident": self.resolve_incident,
        }
        handler = routes.get(operation)
        if not handler:
            return self.err(operation, f"Unknown operation: {operation}")
        try:
            return handler(params)
        except Exception as e:
            return self.err(operation, str(e))

    def get_incidents(self, params: Dict) -> Dict:
        status = params.get("status", "triggered,acknowledged")
        r = self.session.get(
            f"{self.base}/incidents",
            params={"statuses[]": status.split(","), "limit": 20},
            timeout=10,
        )
        if r.status_code != 200:
            return self.err("get_incidents", f"PagerDuty returned {r.status_code}")

        incidents = r.json().get("incidents", [])
        triggered = sum(1 for i in incidents if i.get("status") == "triggered")
        acked = sum(1 for i in incidents if i.get("status") == "acknowledged")
        summary = (
            f"{len(incidents)} incidents — {triggered} triggered, {acked} acknowledged"
        )

        return self.ok(
            "get_incidents",
            {
                "incidents": [
                    {
                        "id": i["id"],
                        "title": i["title"],
                        "status": i["status"],
                        "urgency": i["urgency"],
                    }
                    for i in incidents
                ]
            },
            summary,
        )

    def get_oncall(self, params: Dict) -> Dict:
        r = self.session.get(f"{self.base}/oncalls", params={"limit": 10}, timeout=10)
        if r.status_code != 200:
            return self.err("get_oncall", f"PagerDuty returned {r.status_code}")

        oncalls = r.json().get("oncalls", [])
        names = [o.get("user", {}).get("summary", "Unknown") for o in oncalls]
        summary = f"On-call: {', '.join(set(names)) or 'No one'}"
        return self.ok("get_oncall", {"oncalls": oncalls}, summary)

    def create_incident(self, params: Dict) -> Dict:
        title = params.get("title", "SpeakOpsX Auto-Incident")
        service_id = params.get("service_id", "")
        urgency = params.get("urgency", "high")

        if not service_id:
            return self.err("create_incident", "service_id is required")

        payload = {
            "incident": {
                "type": "incident",
                "title": title,
                "service": {"id": service_id, "type": "service_reference"},
                "urgency": urgency,
            }
        }
        r = self.session.post(f"{self.base}/incidents", json=payload, timeout=10)
        if r.status_code == 201:
            incident = r.json().get("incident", {})
            return self.ok(
                "create_incident", incident, f"Incident created: {incident.get('id')}"
            )
        return self.err(
            "create_incident", f"PagerDuty returned {r.status_code}: {r.text[:100]}"
        )

    def acknowledge_incident(self, params: Dict) -> Dict:
        incident_id = params.get("incident_id")
        if not incident_id:
            return self.err("acknowledge_incident", "incident_id is required")

        payload = {
            "incidents": [
                {
                    "id": incident_id,
                    "type": "incident_reference",
                    "status": "acknowledged",
                }
            ]
        }
        r = self.session.put(f"{self.base}/incidents", json=payload, timeout=10)
        if r.status_code == 200:
            return self.ok(
                "acknowledge_incident",
                {"id": incident_id},
                f"Incident {incident_id} acknowledged",
            )
        return self.err("acknowledge_incident", f"PagerDuty returned {r.status_code}")

    def resolve_incident(self, params: Dict) -> Dict:
        incident_id = params.get("incident_id")
        if not incident_id:
            return self.err("resolve_incident", "incident_id is required")

        payload = {
            "incidents": [
                {"id": incident_id, "type": "incident_reference", "status": "resolved"}
            ]
        }
        r = self.session.put(f"{self.base}/incidents", json=payload, timeout=10)
        if r.status_code == 200:
            return self.ok(
                "resolve_incident",
                {"id": incident_id},
                f"Incident {incident_id} resolved",
            )
        return self.err("resolve_incident", f"PagerDuty returned {r.status_code}")

"""
SpeakOpsX V5 — Slack Plugin
Send alerts, messages and notifications to Slack
"""

import os
import requests
from typing import Dict, Any, List

import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from plugins.base import BasePlugin


class SlackPlugin(BasePlugin):

    name = "slack"
    version = "1.0.0"
    description = "Send notifications and alerts to Slack channels"
    author = "SpeakOpsX Community"

    def __init__(self):
        self.webhook_url = os.environ.get("SLACK_WEBHOOK_URL", "")
        self.bot_token = os.environ.get("SLACK_BOT_TOKEN", "")
        self.default_ch = os.environ.get("SLACK_DEFAULT_CHANNEL", "#devops-alerts")
        self.session = None

    def connect(self) -> bool:
        if not self.webhook_url and not self.bot_token:
            raise ConnectionError("Set SLACK_WEBHOOK_URL or SLACK_BOT_TOKEN")
        self.session = requests.Session()
        if self.bot_token:
            self.session.headers.update({"Authorization": f"Bearer {self.bot_token}"})
        return True

    def health_check(self) -> bool:
        if not self.bot_token:
            return bool(self.webhook_url)
        try:
            r = self.session.get("https://slack.com/api/auth.test", timeout=5)
            return r.json().get("ok", False)
        except Exception:
            return False

    def supported_operations(self) -> List[str]:
        return ["send_message", "send_alert", "send_incident", "list_channels"]

    def execute(self, operation: str, params: Dict) -> Dict:
        routes = {
            "send_message": self.send_message,
            "send_alert": self.send_alert,
            "send_incident": self.send_incident,
            "list_channels": self.list_channels,
        }
        handler = routes.get(operation)
        if not handler:
            return self.err(operation, f"Unknown operation: {operation}")
        try:
            return handler(params)
        except Exception as e:
            return self.err(operation, str(e))

    # ───────────────────────────────────────────────────
    def send_message(self, params: Dict) -> Dict:
        text = params.get("text", "")
        channel = params.get("channel", self.default_ch)

        if not text:
            return self.err("send_message", "text is required")

        payload = {"channel": channel, "text": text}

        if self.webhook_url:
            r = requests.post(self.webhook_url, json={"text": text}, timeout=10)
            success = r.status_code == 200
        else:
            r = self.session.post(
                "https://slack.com/api/chat.postMessage", json=payload, timeout=10
            )
            success = r.json().get("ok", False)

        if success:
            return self.ok(
                "send_message", {"channel": channel}, f"Message sent to {channel}"
            )
        return self.err("send_message", "Slack API error")

    def send_alert(self, params: Dict) -> Dict:
        severity = params.get("severity", "medium")
        message = params.get("message", "")
        channel = params.get("channel", self.default_ch)

        colors = {
            "critical": "#ff0000",
            "high": "#ff6600",
            "medium": "#ffaa00",
            "low": "#0099ff",
        }
        color = colors.get(severity, "#808080")

        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*[{severity.upper()}] SpeakOpsX Alert*\n{message}",
                },
            }
        ]

        payload = {
            "channel": channel,
            "attachments": [{"color": color, "blocks": blocks}],
        }

        if self.webhook_url:
            r = requests.post(
                self.webhook_url,
                json={"text": f"[{severity.upper()}] {message}"},
                timeout=10,
            )
            success = r.status_code == 200
        else:
            r = self.session.post(
                "https://slack.com/api/chat.postMessage", json=payload, timeout=10
            )
            success = r.json().get("ok", False)

        if success:
            return self.ok(
                "send_alert",
                {"severity": severity, "channel": channel},
                f"Alert sent to {channel}",
            )
        return self.err("send_alert", "Slack API error")

    def send_incident(self, params: Dict) -> Dict:
        diagnosis = params.get("diagnosis", {})
        channel = params.get("channel", self.default_ch)

        severity = diagnosis.get("severity", "unknown")
        summary = diagnosis.get("summary", "Incident detected")
        findings = diagnosis.get("findings", [])
        actions = diagnosis.get("suggested_actions", [])

        text = f"🚨 *SpeakOpsX Incident Alert*\n"
        text += f"Severity: *{severity.upper()}*\n"
        text += f"Summary: {summary}\n"

        if findings:
            text += "\n*Findings:*\n"
            for f in findings[:3]:
                text += f"• [{f.get('severity','?').upper()}] {f.get('message','')}\n"

        if actions:
            text += "\n*Suggested Actions:*\n"
            for a in actions[:2]:
                text += f"• {a.get('reason','')}\n"
                text += f"  Command: `{a.get('command','')}`\n"

        return self.send_message({"text": text, "channel": channel})

    def list_channels(self, params: Dict) -> Dict:
        if not self.bot_token:
            return self.err("list_channels", "Bot token required")

        r = self.session.get(
            "https://slack.com/api/conversations.list",
            params={"limit": 100},
            timeout=10,
        )
        data = r.json()
        if not data.get("ok"):
            return self.err("list_channels", data.get("error", "API error"))

        channels = [
            {"name": c["name"], "id": c["id"]} for c in data.get("channels", [])
        ]
        return self.ok(
            "list_channels", {"channels": channels}, f"{len(channels)} channels found"
        )

"""
SpeakOpsX V5 — Auto Responder
Automatic remediation based on incident findings
"""

import sys
import pathlib
import datetime
from typing import Dict, List, Optional

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


# ═══════════════════════════════════════════════════════
# REMEDIATION RULES
# ═══════════════════════════════════════════════════════
RULES = [
    {
        "trigger": "crash_loop",
        "severity": "critical",
        "action": "rollback",
        "description": "Auto-rollback deployment on crash loop",
        "enabled": True,
        "confirm": True,  # always confirm before auto-remediate
    },
    {
        "trigger": "oom_killed",
        "severity": "high",
        "action": "scale_up",
        "description": "Scale up replicas when OOMKilled",
        "enabled": True,
        "confirm": True,
    },
    {
        "trigger": "pending_pods",
        "severity": "medium",
        "action": "notify",
        "description": "Notify team when pods stuck in pending",
        "enabled": True,
        "confirm": False,
    },
]


# ═══════════════════════════════════════════════════════
# AUTO RESPONDER
# ═══════════════════════════════════════════════════════
class AutoResponder:

    def __init__(self, config=None, dry_run: bool = True):
        self.config = config
        self.dry_run = dry_run  # V5 default: dry_run=True for safety
        self.history: List[Dict] = []

    # ───────────────────────────────────────────────────
    # RESPOND TO DIAGNOSIS
    # ───────────────────────────────────────────────────
    def respond(self, diagnosis: Dict) -> List[Dict]:
        findings = diagnosis.get("findings", [])
        actions = []

        for finding in findings:
            finding_type = finding.get("type", "")
            rule = self._find_rule(finding_type)

            if not rule or not rule.get("enabled"):
                continue

            action = self._build_action(finding, rule, diagnosis)
            if action:
                actions.append(action)

                if not self.dry_run and not rule.get("confirm"):
                    self._execute_action(action)

        return actions

    # ───────────────────────────────────────────────────
    # FIND MATCHING RULE
    # ───────────────────────────────────────────────────
    def _find_rule(self, finding_type: str) -> Optional[Dict]:
        for rule in RULES:
            if rule["trigger"] == finding_type:
                return rule
        return None

    # ───────────────────────────────────────────────────
    # BUILD ACTION
    # ───────────────────────────────────────────────────
    def _build_action(
        self, finding: Dict, rule: Dict, diagnosis: Dict
    ) -> Optional[Dict]:
        action_type = rule.get("action")
        pods = finding.get("pods", [])
        namespace = diagnosis.get("namespace", "default")
        timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()

        action = {
            "id": f"{action_type}_{int(datetime.datetime.now().timestamp())}",
            "type": action_type,
            "trigger": finding.get("type"),
            "severity": finding.get("severity"),
            "description": rule.get("description"),
            "namespace": namespace,
            "pods": pods,
            "dry_run": self.dry_run,
            "requires_confirm": rule.get("confirm", True),
            "status": "pending",
            "timestamp": timestamp,
        }

        if action_type == "rollback":
            service = self._extract_service(pods)
            action["command"] = f"rollback {service}"
            action["service"] = service
            action["operation"] = "rollout_undo"

        elif action_type == "scale_up":
            service = self._extract_service(pods)
            action["command"] = f"scale {service} to higher replicas"
            action["service"] = service
            action["operation"] = "scale"

        elif action_type == "notify":
            action["command"] = "notify team"
            action["operation"] = "notify"
            action["message"] = finding.get("message", "")

        return action

    # ───────────────────────────────────────────────────
    # EXECUTE ACTION
    # ───────────────────────────────────────────────────
    def _execute_action(self, action: Dict) -> Dict:
        operation = action.get("operation")
        service = action.get("service", "")
        namespace = action.get("namespace", "default")

        result = {"success": False, "message": "Not executed"}

        try:
            if operation == "rollout_undo" and service:
                from connectors.kubernetes import KubernetesConnector

                k8s_cfg = {}
                if (
                    self.config
                    and self.config.connectors
                    and self.config.connectors.kubernetes
                ):
                    k8s_cfg = self.config.connectors.kubernetes.model_dump()

                k8s = KubernetesConnector(k8s_cfg, namespace=namespace)
                k8s.connect()
                result = k8s.execute(
                    "rollout_undo", {"service": service, "namespace": namespace}
                )

            elif operation == "notify":
                result = {
                    "success": True,
                    "message": f"Notification sent: {action.get('message')}",
                }

        except Exception as e:
            result = {"success": False, "message": str(e)}

        action["status"] = "executed" if result.get("success") else "failed"
        action["result"] = result
        self.history.append(action)
        return result

    # ───────────────────────────────────────────────────
    # EXTRACT SERVICE NAME FROM POD
    # ───────────────────────────────────────────────────
    def _extract_service(self, pods: list) -> str:
        if not pods:
            return "unknown"

        pod = pods[0]
        if isinstance(pod, dict):
            pod = pod.get("pod", "")

        # pod name format: service-replicaset-pod
        parts = str(pod).split("-")
        return "-".join(parts[:-2]) if len(parts) > 2 else parts[0]

    # ───────────────────────────────────────────────────
    # GET HISTORY
    # ───────────────────────────────────────────────────
    def get_history(self, limit: int = 20) -> List[Dict]:
        return self.history[-limit:]

    def get_rules(self) -> List[Dict]:
        return RULES

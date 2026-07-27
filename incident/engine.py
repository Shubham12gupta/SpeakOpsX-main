"""
SpeakOpsX V4 — Incident Engine
Auto-detects infrastructure issues and suggests actions
"""

import sys
import pathlib
import datetime
from typing import Dict, List, Optional, Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


# ═══════════════════════════════════════════════════════
# SEVERITY LEVELS
# ═══════════════════════════════════════════════════════
SEVERITY = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1,
    "none": 0,
}


# ═══════════════════════════════════════════════════════
# INCIDENT ENGINE
# ═══════════════════════════════════════════════════════
class IncidentEngine:

    def __init__(self, config=None):
        self.config = config

    # ───────────────────────────────────────────────────
    # FULL DIAGNOSIS
    # ───────────────────────────────────────────────────
    def diagnose(self, namespace: str = "default") -> Dict:
        findings = []
        suggested_actions = []
        severity = "none"

        try:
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

            # 1. failing pods
            fail_result = k8s.execute("get_failing_pods", {"namespace": namespace})
            fail_data = fail_result.get("data", {})

            crash_loop = fail_data.get("crash_loop", [])
            oom_killed = fail_data.get("oom_killed", [])
            pending = fail_data.get("pending", [])
            failing = fail_data.get("failing", [])

            if crash_loop:
                findings.append(
                    {
                        "type": "crash_loop",
                        "severity": "critical",
                        "message": f"{len(crash_loop)} pod(s) in crash loop",
                        "pods": crash_loop,
                    }
                )
                suggested_actions.append(
                    {
                        "action": "rollback",
                        "reason": "Crash loop detected — last deploy may be broken",
                        "command": "rollback {service}",
                    }
                )
                severity = "critical"

            if oom_killed:
                findings.append(
                    {
                        "type": "oom_killed",
                        "severity": "high",
                        "message": f"{len(oom_killed)} pod(s) OOMKilled — out of memory",
                        "pods": oom_killed,
                    }
                )
                suggested_actions.append(
                    {
                        "action": "increase_memory",
                        "reason": "OOMKilled — memory limits too low",
                        "command": "helm upgrade {release} with higher memory limits",
                    }
                )
                if SEVERITY.get(severity, 0) < SEVERITY["high"]:
                    severity = "high"

            if pending:
                findings.append(
                    {
                        "type": "pending_pods",
                        "severity": "medium",
                        "message": f"{len(pending)} pod(s) stuck in Pending",
                        "pods": pending,
                    }
                )
                suggested_actions.append(
                    {
                        "action": "check_nodes",
                        "reason": "Pending pods — insufficient node capacity",
                        "command": "show pod status",
                    }
                )
                if SEVERITY.get(severity, 0) < SEVERITY["medium"]:
                    severity = "medium"

            if failing:
                findings.append(
                    {
                        "type": "failing_pods",
                        "severity": "high",
                        "message": f"{len(failing)} pod(s) in Failed state",
                        "pods": failing,
                    }
                )
                if SEVERITY.get(severity, 0) < SEVERITY["high"]:
                    severity = "high"

            # 2. recent events
            event_result = k8s.execute(
                "get_events", {"namespace": namespace, "since": "30m"}
            )
            events = event_result.get("data", {}).get("events", [])

            if len(events) > 5:
                findings.append(
                    {
                        "type": "high_event_rate",
                        "severity": "medium",
                        "message": f"{len(events)} warning events in last 30 minutes",
                        "events": events[:5],
                    }
                )

            # 3. resource usage
            usage_result = k8s.execute("get_resource_usage", {"namespace": namespace})
            if usage_result.get("success"):
                usage_data = usage_result.get("data", {}).get("usage", [])
                for pod in usage_data:
                    cpu = pod.get("cpu", "0m")
                    if cpu.endswith("m") and int(cpu[:-1]) > 900:
                        findings.append(
                            {
                                "type": "high_cpu",
                                "severity": "medium",
                                "message": f"Pod {pod['pod']} using {cpu} CPU",
                            }
                        )
                        suggested_actions.append(
                            {
                                "action": "scale_up",
                                "reason": f"High CPU on {pod['pod']}",
                                "command": f"scale {pod['pod'].split('-')[0]} to higher replicas",
                            }
                        )

        except Exception as e:
            findings.append(
                {
                    "type": "diagnosis_error",
                    "severity": "low",
                    "message": f"Could not complete diagnosis: {str(e)}",
                }
            )

        # build summary
        if not findings:
            summary = "All systems healthy — no issues detected"
        else:
            summary = f"{len(findings)} issue(s) found — severity: {severity}"
            if suggested_actions:
                summary += f" — top action: {suggested_actions[0]['reason']}"

        return {
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "namespace": namespace,
            "severity": severity,
            "findings": findings,
            "suggested_actions": suggested_actions,
            "summary": summary,
            "healthy": len(findings) == 0,
        }

    # ───────────────────────────────────────────────────
    # QUICK HEALTH CHECK
    # ───────────────────────────────────────────────────
    def quick_health(self, namespace: str = "default") -> Dict:
        try:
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

            result = k8s.execute("get_failing_pods", {"namespace": namespace})
            data = result.get("data", {})
            issues = data.get("total_issues", 0)

            return {
                "healthy": issues == 0,
                "issues": issues,
                "summary": result.get("summary", ""),
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
        except Exception as e:
            return {
                "healthy": False,
                "issues": -1,
                "summary": f"Health check failed: {str(e)}",
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }


# ═══════════════════════════════════════════════════════
# CLI TEST
# ═══════════════════════════════════════════════════════
if __name__ == "__main__":
    import json

    print("\n🚨  SpeakOpsX Incident Engine\n")
    engine = IncidentEngine()
    result = engine.diagnose()
    print(f"Severity : {result['severity']}")
    print(f"Summary  : {result['summary']}")
    print(f"Findings : {len(result['findings'])}")
    for f in result["findings"]:
        print(f"  [{f['severity'].upper()}] {f['message']}")
    print(f"\nSuggested Actions:")
    for a in result["suggested_actions"]:
        print(f"  → {a['reason']}")
        print(f"    Command: {a['command']}")

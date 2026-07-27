"""
SpeakOpsX V4 — Watcher
Background thread that continuously monitors K8s
and fires alerts when issues are detected
"""

import sys
import time
import pathlib
import threading
import datetime
from typing import Dict, List, Callable, Optional

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


# ═══════════════════════════════════════════════════════
# ALERT EVENT
# ═══════════════════════════════════════════════════════
class Alert:
    def __init__(self, alert_type: str, severity: str, message: str, data: Dict = None):
        self.id = f"{alert_type}_{int(time.time())}"
        self.type = alert_type
        self.severity = severity
        self.message = message
        self.data = data or {}
        self.timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        self.resolved = False

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "type": self.type,
            "severity": self.severity,
            "message": self.message,
            "data": self.data,
            "timestamp": self.timestamp,
            "resolved": self.resolved,
        }


# ═══════════════════════════════════════════════════════
# WATCHER
# ═══════════════════════════════════════════════════════
class K8sWatcher:

    def __init__(
        self,
        config,
        namespace: str = "default",
        interval_sec: int = 30,
    ):
        self.config = config
        self.namespace = namespace
        self.interval = interval_sec
        self.running = False
        self.thread = None
        self.alerts: List[Alert] = []
        self.callbacks: List[Callable] = []
        self.last_state: Dict = {}

    # ───────────────────────────────────────────────────
    # START / STOP
    # ───────────────────────────────────────────────────
    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()
        print(f"✅  Watcher started — checking every {self.interval}s")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        print("🛑  Watcher stopped")

    # ───────────────────────────────────────────────────
    # CALLBACK REGISTRATION
    # ───────────────────────────────────────────────────
    def on_alert(self, callback: Callable):
        self.callbacks.append(callback)

    def _fire(self, alert: Alert):
        self.alerts.append(alert)
        if len(self.alerts) > 100:
            self.alerts = self.alerts[-100:]
        for cb in self.callbacks:
            try:
                cb(alert)
            except Exception:
                pass

    # ───────────────────────────────────────────────────
    # MAIN LOOP
    # ───────────────────────────────────────────────────
    def _loop(self):
        while self.running:
            try:
                self._check()
            except Exception as e:
                print(f"⚠️  Watcher error: {e}")
            time.sleep(self.interval)

    def _check(self):
        try:
            from connectors.kubernetes import KubernetesConnector

            k8s_cfg = {}
            if (
                self.config
                and self.config.connectors
                and self.config.connectors.kubernetes
            ):
                k8s_cfg = self.config.connectors.kubernetes.model_dump()

            k8s = KubernetesConnector(k8s_cfg, namespace=self.namespace)
            k8s.connect()

            # check failing pods
            result = k8s.execute("get_failing_pods", {"namespace": self.namespace})
            data = result.get("data", {})

            crash_loop = data.get("crash_loop", [])
            oom_killed = data.get("oom_killed", [])
            pending = data.get("pending", [])

            prev_crash = set(str(p) for p in self.last_state.get("crash_loop", []))
            curr_crash = set(str(p) for p in crash_loop)
            new_crash = curr_crash - prev_crash

            if new_crash:
                self._fire(
                    Alert(
                        "crash_loop",
                        "critical",
                        f"NEW crash loop detected: {', '.join(new_crash)}",
                        {"pods": list(new_crash)},
                    )
                )

            prev_oom = set(self.last_state.get("oom_killed", []))
            curr_oom = set(oom_killed)
            new_oom = curr_oom - prev_oom

            if new_oom:
                self._fire(
                    Alert(
                        "oom_killed",
                        "high",
                        f"OOMKilled: {', '.join(new_oom)}",
                        {"pods": list(new_oom)},
                    )
                )

            prev_pending = set(self.last_state.get("pending", []))
            curr_pending = set(pending)
            new_pending = curr_pending - prev_pending

            if len(new_pending) > 2:
                self._fire(
                    Alert(
                        "pending_pods",
                        "medium",
                        f"{len(new_pending)} new pods stuck in Pending",
                        {"pods": list(new_pending)},
                    )
                )

            self.last_state = {
                "crash_loop": crash_loop,
                "oom_killed": oom_killed,
                "pending": pending,
                "checked_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }

        except Exception as e:
            print(f"⚠️  Check failed: {e}")

    # ───────────────────────────────────────────────────
    # GET ALERTS
    # ───────────────────────────────────────────────────
    def get_alerts(self, limit: int = 20, unresolved_only: bool = False) -> List[Dict]:
        alerts = self.alerts
        if unresolved_only:
            alerts = [a for a in alerts if not a.resolved]
        return [a.to_dict() for a in reversed(alerts[-limit:])]

    def resolve_alert(self, alert_id: str) -> bool:
        for alert in self.alerts:
            if alert.id == alert_id:
                alert.resolved = True
                return True
        return False

    def get_status(self) -> Dict:
        return {
            "running": self.running,
            "namespace": self.namespace,
            "interval_sec": self.interval,
            "total_alerts": len(self.alerts),
            "unresolved": len([a for a in self.alerts if not a.resolved]),
            "last_check": self.last_state.get("checked_at"),
        }

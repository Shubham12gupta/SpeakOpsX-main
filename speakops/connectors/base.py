"""
SpeakOpsX — Connector Base Class
All connectors extend this
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BaseConnector(ABC):

    name    : str = "base"
    version : str = "1.0.0"

    # ───────────────────────────────────────────────────
    # REQUIRED
    # ───────────────────────────────────────────────────
    @abstractmethod
    def connect(self) -> bool:
        pass

    @abstractmethod
    def execute(self, operation: str, params: Dict) -> Dict:
        pass

    @abstractmethod
    def health_check(self) -> bool:
        pass

    # ───────────────────────────────────────────────────
    # HELPERS
    # ───────────────────────────────────────────────────
    def ok(self, operation: str, data: Any, summary: str) -> Dict:
        return {
            "success"  : True,
            "operation": operation,
            "data"     : data,
            "summary"  : summary,
            "error"    : None,
        }

    def err(self, operation: str, error: str) -> Dict:
        return {
            "success"  : False,
            "operation": operation,
            "data"     : None,
            "summary"  : f"Failed: {error}",
            "error"    : error,
        }

    def _resolve_env(self, value: str) -> str:
        import os
        if value and str(value).startswith("${") and str(value).endswith("}"):
            return os.environ.get(value[2:-1], "")
        return value or ""

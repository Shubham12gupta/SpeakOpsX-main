"""
SpeakOpsX V4 — Plugin Base Class
All community connectors extend this
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BasePlugin(ABC):

    name        : str = "base"
    version     : str = "1.0.0"
    description : str = ""
    author      : str = ""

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

    @abstractmethod
    def supported_operations(self) -> list:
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
            "plugin"   : self.name,
        }

    def err(self, operation: str, error: str) -> Dict:
        return {
            "success"  : False,
            "operation": operation,
            "data"     : None,
            "summary"  : f"Failed: {error}",
            "error"    : error,
            "plugin"   : self.name,
        }

    def info(self) -> Dict:
        return {
            "name"       : self.name,
            "version"    : self.version,
            "description": self.description,
            "author"     : self.author,
            "operations" : self.supported_operations(),
        }

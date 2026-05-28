"""
SpeakOpsX V4 — Plugin Registry
Discovers, loads and manages plugins
"""
import sys
import importlib
import pathlib
from typing import Dict, List, Optional, Type
from plugins.base import BasePlugin


class PluginRegistry:

    def __init__(self):
        self._plugins: Dict[str, BasePlugin] = {}

    # ───────────────────────────────────────────────────
    # REGISTER
    # ───────────────────────────────────────────────────
    def register(self, plugin: BasePlugin) -> bool:
        try:
            plugin.connect()
            self._plugins[plugin.name] = plugin
            print(f"✅  Plugin loaded: {plugin.name} v{plugin.version}")
            return True
        except Exception as e:
            print(f"❌  Plugin failed: {plugin.name} — {e}")
            return False

    # ───────────────────────────────────────────────────
    # AUTO DISCOVER from plugins/ folder
    # ───────────────────────────────────────────────────
    def discover(self, plugins_dir: str = "plugins") -> int:
        path    = pathlib.Path(plugins_dir)
        loaded  = 0

        for f in path.glob("*.py"):
            if f.name.startswith("_") or f.name in ("base.py", "registry.py"):
                continue
            try:
                module_name = f"plugins.{f.stem}"
                module      = importlib.import_module(module_name)

                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if (
                        isinstance(attr, type)
                        and issubclass(attr, BasePlugin)
                        and attr is not BasePlugin
                    ):
                        instance = attr()
                        if self.register(instance):
                            loaded += 1

            except Exception as e:
                print(f"⚠️  Could not load plugin {f.stem}: {e}")

        return loaded

    # ───────────────────────────────────────────────────
    # GET / LIST
    # ───────────────────────────────────────────────────
    def get(self, name: str) -> Optional[BasePlugin]:
        return self._plugins.get(name)

    def list_plugins(self) -> List[Dict]:
        return [p.info() for p in self._plugins.values()]

    def execute(self, plugin_name: str, operation: str, params: Dict) -> Dict:
        plugin = self.get(plugin_name)
        if not plugin:
            return {
                "success": False,
                "error"  : f"Plugin '{plugin_name}' not found",
                "summary": f"Plugin not registered",
            }
        return plugin.execute(operation, params)

    def health_check_all(self) -> Dict[str, bool]:
        return {
            name: plugin.health_check()
            for name, plugin in self._plugins.items()
        }

    def __len__(self):
        return len(self._plugins)


# global registry instance
registry = PluginRegistry()

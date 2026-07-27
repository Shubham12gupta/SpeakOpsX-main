"""
SpeakOpsX — Status Routes
GET /api/status      — full system status
GET /api/pods        — kubernetes pods
GET /api/connectors  — connector health
"""

import os
import sys
import pathlib
import datetime
from fastapi import APIRouter, Request, Depends, HTTPException

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.models.response import StatusResponse, PodsResponse, PodInfo
from api.middleware.auth import get_api_key

router = APIRouter()


# ── GET /api/status ──────────────────────────────────
@router.get("/status", response_model=StatusResponse)
async def get_status(
    request: Request,
    api_key: str = Depends(get_api_key),
):
    config = request.app.state.config

    uptime = None
    if hasattr(request.app.state, "start_time"):
        delta = (
            datetime.datetime.now(datetime.timezone.utc) - request.app.state.start_time
        )
        uptime = str(delta).split(".")[0]

    connectors_status = {}

    if config and config.connectors:

        # kubernetes
        if config.connectors.kubernetes:
            try:
                from connectors.kubernetes import KubernetesConnector

                k8s_cfg = config.connectors.kubernetes.model_dump()
                k8s = KubernetesConnector(k8s_cfg)
                k8s.connect()
                healthy = k8s.health_check()
                connectors_status["kubernetes"] = {
                    "configured": True,
                    "healthy": healthy,
                    "details": "Cluster reachable" if healthy else "Unreachable",
                }
            except Exception as e:
                connectors_status["kubernetes"] = {
                    "configured": True,
                    "healthy": False,
                    "details": str(e)[:80],
                }

        # jenkins
        if config.connectors.jenkins:
            try:
                import requests as req

                url = config.connectors.jenkins.url or ""
                url = url.replace("${JENKINS_URL}", os.environ.get("JENKINS_URL", ""))
                resp = req.get(f"{url}/api/json", timeout=3)
                connectors_status["jenkins"] = {
                    "configured": True,
                    "healthy": resp.status_code == 200,
                    "details": (
                        "Jenkins reachable"
                        if resp.status_code == 200
                        else f"HTTP {resp.status_code}"
                    ),
                }
            except Exception as e:
                connectors_status["jenkins"] = {
                    "configured": True,
                    "healthy": False,
                    "details": str(e)[:80],
                }

        # argocd
        if config.connectors.argocd:
            try:
                import requests as req

                url = config.connectors.argocd.url or ""
                url = url.replace("${ARGOCD_URL}", os.environ.get("ARGOCD_URL", ""))
                resp = req.get(
                    f"{url}/api/v1/applications?limit=1", timeout=3, verify=False
                )
                connectors_status["argocd"] = {
                    "configured": True,
                    "healthy": resp.status_code == 200,
                    "details": (
                        "ArgoCD reachable"
                        if resp.status_code == 200
                        else f"HTTP {resp.status_code}"
                    ),
                }
            except Exception as e:
                connectors_status["argocd"] = {
                    "configured": True,
                    "healthy": False,
                    "details": str(e)[:80],
                }

        # grafana
        if config.connectors.grafana:
            try:
                import requests as req

                url = config.connectors.grafana.url or ""
                url = url.replace("${GRAFANA_URL}", os.environ.get("GRAFANA_URL", ""))
                resp = req.get(f"{url}/api/health", timeout=3)
                connectors_status["grafana"] = {
                    "configured": True,
                    "healthy": resp.status_code == 200,
                    "details": (
                        "Grafana reachable"
                        if resp.status_code == 200
                        else f"HTTP {resp.status_code}"
                    ),
                }
            except Exception as e:
                connectors_status["grafana"] = {
                    "configured": True,
                    "healthy": False,
                    "details": str(e)[:80],
                }

    envs = list(config.environments.keys()) if config else []

    return StatusResponse(
        speakopsx_version="3.0.0",
        uptime=uptime,
        config_loaded=config is not None,
        project=config.meta.project_name if config else None,
        active_environment=envs[0] if envs else None,
        connectors=connectors_status,
    )


# ── GET /api/pods ────────────────────────────────────
@router.get("/pods", response_model=PodsResponse)
async def get_pods(
    namespace: str = "default",
    request: Request = None,
    api_key: str = Depends(get_api_key),
):
    config = request.app.state.config
    if not config:
        raise HTTPException(status_code=503, detail="Config not loaded")

    try:
        from connectors.kubernetes import KubernetesConnector

        k8s_cfg = {}
        if config.connectors and config.connectors.kubernetes:
            k8s_cfg = config.connectors.kubernetes.model_dump()

        k8s = KubernetesConnector(k8s_cfg, namespace=namespace)
        k8s.connect()
        result = k8s.execute("get_pods", {"namespace": namespace})

        if not result.get("success"):
            raise HTTPException(status_code=500, detail=result.get("error"))

        pods_raw = result.get("data", {}).get("pods", [])
        pods = [PodInfo(**p) for p in pods_raw]

        return PodsResponse(
            success=True,
            pods=pods,
            total=len(pods),
            summary=result.get("summary", ""),
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── GET /api/connectors ──────────────────────────────
@router.get("/connectors")
async def get_connectors(
    request: Request,
    api_key: str = Depends(get_api_key),
):
    config = request.app.state.config
    if not config:
        raise HTTPException(status_code=503, detail="Config not loaded")

    result = []
    if config.connectors:
        for name in ["kubernetes", "jenkins", "argocd", "grafana"]:
            configured = getattr(config.connectors, name, None) is not None
            result.append({"name": name, "configured": configured})

    return {"connectors": result, "total": len(result)}

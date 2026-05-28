"""
SpeakOpsX — Config Routes
GET /api/config/validate — validate voice.config.yaml
GET /api/config/intents  — list all voice commands
GET /api/config/envs     — list environments
"""
import sys
import pathlib
from fastapi import APIRouter, Request, Depends, HTTPException

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.models.response import ConfigResponse
from api.middleware.auth import get_api_key
from config.schema       import load_and_validate, get_all_intents

router = APIRouter()


# ── GET /api/config/validate ─────────────────────────
@router.get("/config/validate", response_model=ConfigResponse)
async def validate_config(
    request : Request,
    api_key : str = Depends(get_api_key),
):
    try:
        config     = load_and_validate()
        connectors = []
        if config.connectors:
            for name in ["kubernetes", "jenkins", "argocd", "grafana"]:
                if getattr(config.connectors, name, None):
                    connectors.append(name)

        intents = get_all_intents(config)

        return ConfigResponse(
            valid          = True,
            project        = config.meta.project_name,
            version        = config.meta.version,
            environments   = list(config.environments.keys()),
            connectors     = connectors,
            total_intents  = len(intents),
        )

    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="voice.config.yaml not found")
    except ValueError as e:
        return ConfigResponse(
            valid=False, project=None, version=None,
            environments=[], connectors=[], total_intents=0,
            errors=[str(e)],
        )


# ── GET /api/config/intents ──────────────────────────
@router.get("/config/intents")
async def get_intents(
    request : Request,
    api_key : str = Depends(get_api_key),
):
    config = request.app.state.config
    if not config:
        raise HTTPException(status_code=503, detail="Config not loaded")

    intents = get_all_intents(config)
    return {"intents": intents, "total": len(intents)}


# ── GET /api/config/envs ─────────────────────────────
@router.get("/config/envs")
async def get_environments(
    request : Request,
    api_key : str = Depends(get_api_key),
):
    config = request.app.state.config
    if not config:
        raise HTTPException(status_code=503, detail="Config not loaded")

    envs = {
        name: {
            "namespace"   : env.namespace,
            "auto_confirm": env.auto_confirm,
            "restrictions": env.restrictions,
        }
        for name, env in config.environments.items()
    }

    return {"environments": envs, "total": len(envs)}

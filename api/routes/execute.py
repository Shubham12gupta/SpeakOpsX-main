"""
SpeakOpsX — Execute Routes
POST /api/execute   — run a voice/text command
POST /api/dry-run   — preview without executing
"""
import sys
import pathlib
from fastapi import APIRouter, HTTPException, Request, Depends

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.models.request  import ExecuteRequest, DryRunRequest
from api.models.response import ExecuteResponse
from api.middleware.auth import get_api_key
from engine.intent       import parse_intent
from security.engine     import security_check

router = APIRouter()


# ── connector router ─────────────────────────────────
def execute_connector(intent: dict, config) -> dict:
    connector_name = intent.get("connector")
    operation      = intent.get("operation")
    params         = intent.get("params", {})

    if connector_name == "kubernetes":
        from connectors.kubernetes import KubernetesConnector
        ns       = "default"
        env_name = intent.get("environment", "staging")
        env_cfg  = config.environments.get(env_name)
        if env_cfg and env_cfg.namespace:
            ns = env_cfg.namespace
        k8s_cfg = {}
        if config.connectors and config.connectors.kubernetes:
            k8s_cfg = config.connectors.kubernetes.model_dump()
        c = KubernetesConnector(k8s_cfg, namespace=ns)
        c.connect()
        return c.execute(operation, params)

    elif connector_name == "jenkins":
        from connectors.jenkins import JenkinsConnector
        cfg = {}
        if config.connectors and config.connectors.jenkins:
            cfg = config.connectors.jenkins.model_dump()
        c = JenkinsConnector(cfg)
        c.connect()
        return c.execute(operation, params)

    elif connector_name == "argocd":
        from connectors.argocd import ArgocdConnector
        cfg = {}
        if config.connectors and config.connectors.argocd:
            cfg = config.connectors.argocd.model_dump()
        c = ArgocdConnector(cfg)
        c.connect()
        return c.execute(operation, params)

    elif connector_name == "grafana":
        from connectors.grafana import GrafanaConnector
        cfg = {}
        if config.connectors and config.connectors.grafana:
            cfg = config.connectors.grafana.model_dump()
        c = GrafanaConnector(cfg)
        c.connect()
        return c.execute(operation, params)

    return {
        "success": False,
        "summary": f"Connector '{connector_name}' not implemented",
        "error"  : f"Unknown connector: {connector_name}",
    }


# ── POST /api/execute ────────────────────────────────
@router.post("/execute", response_model=ExecuteResponse)
async def execute(
    body    : ExecuteRequest,
    request : Request,
    api_key : str = Depends(get_api_key),
):
    config = request.app.state.config
    logger = request.app.state.logger

    if not config:
        raise HTTPException(status_code=503, detail="Config not loaded")

    # 1. parse intent
    try:
        intent = parse_intent(body.text, environment=body.environment, user_role=body.user_role)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # 2. security check
    try:
        decision = security_check(intent)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

    # 3. dry run
    if body.dry_run or decision.get("dry_run"):
        return ExecuteResponse(
            success     = True,
            dry_run     = True,
            preview     = decision.get("preview"),
            operation   = intent.get("operation"),
            connector   = intent.get("connector"),
            environment = intent.get("environment"),
            risk_level  = decision.get("summary", {}).get("risk_level"),
            blast_radius= decision.get("summary", {}).get("blast_radius"),
            warnings    = decision.get("summary", {}).get("warnings", []),
            confidence  = intent.get("confidence"),
        )

    # 4. needs confirmation
    if decision.get("needs_confirmation") and not body.confirm:
        return ExecuteResponse(
            success              = False,
            needs_confirmation   = True,
            confirmation_reasons = decision.get("confirmation_reasons", []),
            operation            = intent.get("operation"),
            connector            = intent.get("connector"),
            environment          = intent.get("environment"),
            risk_level           = decision.get("summary", {}).get("risk_level"),
            warnings             = decision.get("summary", {}).get("warnings", []),
            confidence           = intent.get("confidence"),
            error                = "Confirmation required. Resend with confirm=true",
        )

    # 5. blocked
    if not decision.get("approved") and not decision.get("needs_confirmation"):
        logger.log_security_event(
            "BLOCKED", body.user_role,
            intent.get("operation", ""),
            decision.get("rejection_reason", ""),
            body.environment,
        )
        raise HTTPException(
            status_code = 403,
            detail      = decision.get("rejection_reason", "Blocked by security policy"),
        )

    # 6. execute
    result     = execute_connector(intent, config)
    request_id = logger.log(intent, decision, result)

    return ExecuteResponse(
        success        = result.get("success", False),
        request_id     = request_id,
        operation      = intent.get("operation"),
        connector      = intent.get("connector"),
        environment    = intent.get("environment"),
        result_summary = result.get("summary"),
        data           = result.get("data"),
        risk_level     = decision.get("summary", {}).get("risk_level"),
        blast_radius   = decision.get("summary", {}).get("blast_radius"),
        warnings       = decision.get("summary", {}).get("warnings", []),
        confidence     = intent.get("confidence"),
        error          = result.get("error"),
    )


# ── POST /api/dry-run ────────────────────────────────
@router.post("/dry-run", response_model=ExecuteResponse)
async def dry_run_route(
    body    : DryRunRequest,
    request : Request,
    api_key : str = Depends(get_api_key),
):
    return await execute(
        ExecuteRequest(
            text        = body.text,
            environment = body.environment,
            user_role   = body.user_role,
            dry_run     = True,
        ),
        request,
        api_key,
    )

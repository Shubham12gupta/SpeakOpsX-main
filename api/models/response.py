"""
SpeakOpsX — Response Models
"""
from pydantic import BaseModel
from typing import Optional, Dict, Any, List


class ExecuteResponse(BaseModel):
    success              : bool
    request_id           : Optional[str]   = None
    operation            : Optional[str]   = None
    connector            : Optional[str]   = None
    environment          : Optional[str]   = None
    result_summary       : Optional[str]   = None
    data                 : Optional[Any]   = None
    needs_confirmation   : bool            = False
    confirmation_reasons : List[str]       = []
    dry_run              : bool            = False
    preview              : Optional[Dict]  = None
    risk_level           : Optional[str]   = None
    blast_radius         : Optional[str]   = None
    warnings             : List[str]       = []
    confidence           : Optional[float] = None
    error                : Optional[str]   = None


class ConnectorHealth(BaseModel):
    name        : str
    configured  : bool
    healthy     : Optional[bool] = None
    details     : Optional[str]  = None


class StatusResponse(BaseModel):
    speakopsx_version   : str
    uptime              : Optional[str]
    config_loaded       : bool
    project             : Optional[str]
    active_environment  : Optional[str]
    connectors          : Dict[str, Any]


class PodInfo(BaseModel):
    name     : str
    status   : str
    restarts : int
    age      : str
    node     : Optional[str] = None


class PodsResponse(BaseModel):
    success : bool
    pods    : List[PodInfo]
    total   : int
    summary : str
    error   : Optional[str] = None


class AuditEntry(BaseModel):
    request_id     : Optional[str]
    timestamp      : Optional[str]
    operation      : Optional[str]
    connector      : Optional[str]
    environment    : Optional[str]
    user_role      : Optional[str]
    success        : Optional[bool]
    risk_level     : Optional[str]
    result_summary : Optional[str]


class AuditResponse(BaseModel):
    entries : List[AuditEntry]
    total   : int
    stats   : Optional[Dict] = None


class ConfigResponse(BaseModel):
    valid          : bool
    project        : Optional[str]
    version        : Optional[str]
    environments   : List[str]
    connectors     : List[str]
    total_intents  : int
    warnings       : List[str] = []
    errors         : List[str] = []

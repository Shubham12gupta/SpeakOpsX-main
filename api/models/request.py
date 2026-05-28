"""
SpeakOpsX — Request Models
"""
from pydantic import BaseModel, Field
from typing import Optional


class ExecuteRequest(BaseModel):
    text        : str  = Field(...,              description="Voice command as text")
    environment : str  = Field("staging",        description="Target environment")
    user_role   : str  = Field("senior_engineer",description="RBAC role")
    dry_run     : bool = Field(False,            description="Preview only")
    confirm     : bool = Field(False,            description="Pre-confirm dangerous ops")

    class Config:
        json_schema_extra = {
            "example": {
                "text"       : "scale payment to 5 replicas",
                "environment": "staging",
                "user_role"  : "senior_engineer",
                "dry_run"    : False,
                "confirm"    : False,
            }
        }


class DryRunRequest(BaseModel):
    text        : str = Field(..., description="Command to preview")
    environment : str = Field("staging")
    user_role   : str = Field("senior_engineer")


class EnrollRequest(BaseModel):
    user_id      : str = Field(..., description="User identifier")
    audio_base64 : str = Field(..., description="Base64 encoded audio")
    sample_num   : int = Field(1,   description="Sample number 1-3")

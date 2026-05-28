"""
SpeakOpsX — API Key Auth Middleware
"""
import os
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

API_KEY_NAME   = "X-SpeakOpsX-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


def get_api_key(api_key: str = Security(api_key_header)) -> str:
    expected = os.environ.get("SPEAKOPSX_API_KEY", "")

    # no key configured — dev mode open access
    if not expected:
        return "dev-mode"

    if api_key == expected:
        return api_key

    raise HTTPException(
        status_code = status.HTTP_401_UNAUTHORIZED,
        detail      = "Invalid or missing API key. Set X-SpeakOpsX-Key header.",
    )

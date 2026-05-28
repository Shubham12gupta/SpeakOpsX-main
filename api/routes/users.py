"""
SpeakOpsX V5 — Users Routes
POST /api/auth/register
POST /api/auth/login
POST /api/auth/refresh
GET  /api/auth/me
GET  /api/auth/github
GET  /api/auth/github/callback
GET  /api/auth/google
GET  /api/auth/google/callback
"""
import sys
import uuid
import pathlib
import datetime
import hashlib
import json
from typing import Optional

from fastapi import APIRouter, Request, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from api.middleware.auth import get_api_key
from cloud.auth.jwt import create_access_token, create_refresh_token, verify_access_token, verify_refresh_token
from cloud.auth.sso import github_auth_url, github_exchange_code, google_auth_url, google_exchange_code

router = APIRouter()

USERS_FILE = pathlib.Path.home() / ".speakopsx" / "cloud" / "users.json"
USERS_FILE.parent.mkdir(parents=True, exist_ok=True)


# ═══════════════════════════════════════════════════════
# USER STORE
# ═══════════════════════════════════════════════════════
def _load_users() -> dict:
    if USERS_FILE.exists():
        try:
            return json.loads(USERS_FILE.read_text())
        except Exception:
            pass
    return {}

def _save_users(users: dict):
    USERS_FILE.write_text(json.dumps(users, indent=2))

def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def _find_user_by_email(email: str) -> Optional[dict]:
    users = _load_users()
    return next((u for u in users.values() if u.get("email") == email), None)

def _find_user_by_id(user_id: str) -> Optional[dict]:
    return _load_users().get(user_id)

def _create_user(email: str, name: str, provider: str = "local", password_hash: str = "") -> dict:
    users   = _load_users()
    user_id = str(uuid.uuid4())[:12]
    user    = {
        "id"           : user_id,
        "email"        : email,
        "name"         : name,
        "provider"     : provider,
        "password_hash": password_hash,
        "created_at"   : datetime.datetime.utcnow().isoformat(),
        "plan"         : "free",
    }
    users[user_id] = user
    _save_users(users)
    return user


# ═══════════════════════════════════════════════════════
# MODELS
# ═══════════════════════════════════════════════════════
class RegisterRequest(BaseModel):
    email   : str
    name    : str
    password: str

class LoginRequest(BaseModel):
    email   : str
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str


# ═══════════════════════════════════════════════════════
# REGISTER
# ═══════════════════════════════════════════════════════
@router.post("/auth/register")
async def register(body: RegisterRequest):
    if _find_user_by_email(body.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    user = _create_user(
        email         = body.email,
        name          = body.name,
        provider      = "local",
        password_hash = _hash_password(body.password),
    )

    access  = create_access_token({"sub": user["id"], "email": user["email"]})
    refresh = create_refresh_token({"sub": user["id"]})

    return {
        "access_token" : access,
        "refresh_token": refresh,
        "token_type"   : "bearer",
        "user"         : {"id": user["id"], "email": user["email"], "name": user["name"]},
    }


# ═══════════════════════════════════════════════════════
# LOGIN
# ═══════════════════════════════════════════════════════
@router.post("/auth/login")
async def login(body: LoginRequest):
    user = _find_user_by_email(body.email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if user.get("provider") != "local":
        raise HTTPException(status_code=400, detail=f"Use {user['provider']} login")

    if user.get("password_hash") != _hash_password(body.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access  = create_access_token({"sub": user["id"], "email": user["email"]})
    refresh = create_refresh_token({"sub": user["id"]})

    return {
        "access_token" : access,
        "refresh_token": refresh,
        "token_type"   : "bearer",
        "user"         : {"id": user["id"], "email": user["email"], "name": user["name"]},
    }


# ═══════════════════════════════════════════════════════
# REFRESH
# ═══════════════════════════════════════════════════════
@router.post("/auth/refresh")
async def refresh_token(body: RefreshRequest):
    payload = verify_refresh_token(body.refresh_token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    user = _find_user_by_id(payload.get("sub", ""))
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    access = create_access_token({"sub": user["id"], "email": user["email"]})
    return {"access_token": access, "token_type": "bearer"}


# ═══════════════════════════════════════════════════════
# ME
# ═══════════════════════════════════════════════════════
@router.get("/auth/me")
async def get_me(request: Request):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Token required")

    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = _find_user_by_id(payload.get("sub", ""))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "id"        : user["id"],
        "email"     : user["email"],
        "name"      : user["name"],
        "provider"  : user["provider"],
        "plan"      : user.get("plan", "free"),
        "created_at": user["created_at"],
    }


# ═══════════════════════════════════════════════════════
# GITHUB SSO
# ═══════════════════════════════════════════════════════
@router.get("/auth/github")
async def github_login():
    return RedirectResponse(github_auth_url())

@router.get("/auth/github/callback")
async def github_callback(code: str, state: str):
    user_info = await github_exchange_code(code, state)
    if not user_info:
        raise HTTPException(status_code=400, detail="GitHub OAuth failed")

    user = _find_user_by_email(user_info["email"])
    if not user:
        user = _create_user(
            email    = user_info["email"],
            name     = user_info["name"],
            provider = "github",
        )

    access  = create_access_token({"sub": user["id"], "email": user["email"]})
    refresh = create_refresh_token({"sub": user["id"]})

    return {
        "access_token" : access,
        "refresh_token": refresh,
        "token_type"   : "bearer",
        "user"         : {"id": user["id"], "email": user["email"], "name": user["name"]},
    }


# ═══════════════════════════════════════════════════════
# GOOGLE SSO
# ═══════════════════════════════════════════════════════
@router.get("/auth/google")
async def google_login():
    return RedirectResponse(google_auth_url())

@router.get("/auth/google/callback")
async def google_callback(code: str, state: str):
    user_info = await google_exchange_code(code, state)
    if not user_info:
        raise HTTPException(status_code=400, detail="Google OAuth failed")

    user = _find_user_by_email(user_info["email"])
    if not user:
        user = _create_user(
            email    = user_info["email"],
            name     = user_info["name"],
            provider = "google",
        )

    access  = create_access_token({"sub": user["id"], "email": user["email"]})
    refresh = create_refresh_token({"sub": user["id"]})

    return {
        "access_token" : access,
        "refresh_token": refresh,
        "token_type"   : "bearer",
        "user"         : {"id": user["id"], "email": user["email"], "name": user["name"]},
    }

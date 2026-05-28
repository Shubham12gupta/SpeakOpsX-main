"""
SpeakOpsX V5 — SSO / OAuth2
GitHub + Google OAuth2 integration
"""
import os
import httpx
import secrets
from typing import Dict, Optional


GITHUB_CLIENT_ID     = os.environ.get("GITHUB_CLIENT_ID", "")
GITHUB_CLIENT_SECRET = os.environ.get("GITHUB_CLIENT_SECRET", "")
GOOGLE_CLIENT_ID     = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")

REDIRECT_BASE = os.environ.get("SPEAKOPSX_URL", "http://localhost:8000")


# ═══════════════════════════════════════════════════════
# STATE STORE — prevents CSRF
# ═══════════════════════════════════════════════════════
_states = set()

def generate_state() -> str:
    state = secrets.token_urlsafe(32)
    _states.add(state)
    return state

def verify_state(state: str) -> bool:
    if state in _states:
        _states.discard(state)
        return True
    return False


# ═══════════════════════════════════════════════════════
# GITHUB OAUTH
# ═══════════════════════════════════════════════════════
def github_auth_url() -> str:
    state = generate_state()
    return (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={GITHUB_CLIENT_ID}"
        f"&redirect_uri={REDIRECT_BASE}/api/auth/github/callback"
        f"&scope=user:email"
        f"&state={state}"
    )

async def github_exchange_code(code: str, state: str) -> Optional[Dict]:
    if not verify_state(state):
        return None

    async with httpx.AsyncClient() as client:
        # exchange code for token
        token_resp = await client.post(
            "https://github.com/login/oauth/access_token",
            json={
                "client_id"    : GITHUB_CLIENT_ID,
                "client_secret": GITHUB_CLIENT_SECRET,
                "code"         : code,
            },
            headers={"Accept": "application/json"},
        )
        token_data = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            return None

        # get user info
        user_resp = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept"       : "application/json",
            }
        )
        user = user_resp.json()

        # get email
        email_resp = await client.get(
            "https://api.github.com/user/emails",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        emails = email_resp.json()
        primary_email = next(
            (e["email"] for e in emails if e.get("primary")),
            user.get("email", "")
        )

    return {
        "provider"  : "github",
        "id"        : str(user["id"]),
        "username"  : user.get("login"),
        "email"     : primary_email,
        "name"      : user.get("name") or user.get("login"),
        "avatar_url": user.get("avatar_url"),
    }


# ═══════════════════════════════════════════════════════
# GOOGLE OAUTH
# ═══════════════════════════════════════════════════════
def google_auth_url() -> str:
    state = generate_state()
    return (
        f"https://accounts.google.com/o/oauth2/v2/auth"
        f"?client_id={GOOGLE_CLIENT_ID}"
        f"&redirect_uri={REDIRECT_BASE}/api/auth/google/callback"
        f"&response_type=code"
        f"&scope=openid email profile"
        f"&state={state}"
    )

async def google_exchange_code(code: str, state: str) -> Optional[Dict]:
    if not verify_state(state):
        return None

    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id"    : GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "code"         : code,
                "grant_type"   : "authorization_code",
                "redirect_uri" : f"{REDIRECT_BASE}/api/auth/google/callback",
            },
        )
        token_data   = token_resp.json()
        access_token = token_data.get("access_token")
        if not access_token:
            return None

        user_resp = await client.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        user = user_resp.json()

    return {
        "provider"  : "google",
        "id"        : user.get("id"),
        "username"  : user.get("email", "").split("@")[0],
        "email"     : user.get("email"),
        "name"      : user.get("name"),
        "avatar_url": user.get("picture"),
    }

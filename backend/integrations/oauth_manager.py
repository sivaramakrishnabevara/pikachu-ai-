"""
PIKACHU AI — OAuth 2.0 State, PKCE & DPAPI Credential Manager (Section 32)
"""
from __future__ import annotations

import base64
import hashlib
import secrets
import time
from typing import Any

from app.utils.security import delete_secret_dpapi, load_secret_dpapi, store_secret_dpapi

# In-memory short-lived OAuth state store (state -> {platform, code_verifier, created_at})
_OAUTH_STATES: dict[str, dict[str, Any]] = {}


def create_oauth_state(platform: str, use_pkce: bool = True) -> dict[str, str]:
    state = secrets.token_urlsafe(24)
    code_verifier = secrets.token_urlsafe(48) if use_pkce else ""
    code_challenge = ""
    if use_pkce:
        digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
        code_challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

    _OAUTH_STATES[state] = {
        "platform": platform,
        "code_verifier": code_verifier,
        "created_at": time.time(),
    }
    return {"state": state, "code_verifier": code_verifier, "code_challenge": code_challenge}


def verify_oauth_state(state: str, expected_platform: str) -> dict[str, Any]:
    entry = _OAUTH_STATES.pop(state, None)
    if not entry:
        raise ValueError("Invalid or expired OAuth state parameter")
    if entry["platform"] != expected_platform:
        raise ValueError("OAuth state platform mismatch")
    if time.time() - entry["created_at"] > 600:
        raise ValueError("OAuth state expired (older than 10 minutes)")
    return entry


def save_platform_tokens(platform: str, account_id: str, token_data: dict[str, Any]) -> str:
    target = f"pikachu_ai_{platform}_{account_id}"
    return store_secret_dpapi(target, token_data)


def load_platform_tokens(platform: str, account_id: str) -> dict[str, Any] | None:
    target = f"pikachu_ai_{platform}_{account_id}"
    return load_secret_dpapi(target)


def delete_platform_tokens(platform: str, account_id: str) -> bool:
    target = f"pikachu_ai_{platform}_{account_id}"
    return delete_secret_dpapi(target)

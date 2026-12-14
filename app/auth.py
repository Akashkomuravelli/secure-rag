import hashlib
import secrets
from fastapi import Header, HTTPException, status
from app.db import get_conn

def generate_api_key() -> str:
    return "sk_" + secrets.token_urlsafe(32)

def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()

def get_current_user(x_api_key: str = Header(default=None)):
    if not x_api_key:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing API key")

    conn = get_conn()
    user = conn.execute(
        "SELECT id, username FROM users WHERE key_hash = ?",
        (hash_key(x_api_key),),
    ).fetchone()
    conn.close()

    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")
    return {"id": user["id"], "username": user["username"]}
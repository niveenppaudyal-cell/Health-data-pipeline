from app.audit import log_event
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer

load_dotenv()

ph = PasswordHasher()
DUMMY_HASH = ph.hash("dummy-password")   # used so unknown users take the same time as real ones
ALGORITHM = "HS256"
TOKEN_MINUTES = 30
ROLES = ("admin", "researcher")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


def _conn():
    conn = sqlite3.connect(os.environ.get("DB_PATH", "users.db"))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "username TEXT PRIMARY KEY, "
        "password_hash TEXT NOT NULL, "
        "role TEXT NOT NULL CHECK(role IN ('admin','researcher')))"
    )
    return conn


def create_user(username: str, password: str, role: str) -> None:
    if role not in ROLES:
        raise ValueError("Invalid role")
    with closing(_conn()) as conn, conn:
        conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, ph.hash(password), role),
        )


def _get_user(username: str):
    with closing(_conn()) as conn:
        return conn.execute(
            "SELECT password_hash, role FROM users WHERE username = ?", (username,)
        ).fetchone()


def authenticate(username: str, password: str):
    """Returns the role if credentials are correct, otherwise None."""
    row = _get_user(username)
    stored_hash = row[0] if row else DUMMY_HASH
    try:
        ph.verify(stored_hash, password)
    except VerifyMismatchError:
        return None
    return row[1] if row else None


def create_token(username: str, role: str) -> str:
    payload = {
        "sub": username,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES),
    }
    return jwt.encode(payload, os.environ["JWT_SECRET"], algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_error = HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, os.environ["JWT_SECRET"], algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise credentials_error
    row = _get_user(payload.get("sub", ""))
    if row is None:                      # user was deleted after the token was issued
        raise credentials_error
    return {"username": payload["sub"], "role": row[1]}   # role comes from the DB, not the token


def require_role(*allowed: str):
        def checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in allowed:
            log_event(user["username"], "access_denied", None, False)
            raise HTTPException(status_code=403, detail="Not allowed for your role")
        return user
    return checker
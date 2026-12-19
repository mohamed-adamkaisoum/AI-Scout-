"""PostgreSQL recruiter accounts. Provisioning is restricted to the operator CLI."""
import getpass
import hashlib
import os
import secrets
import sys
from contextlib import contextmanager

import psycopg
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/auth")
COOKIE = "__Host-scout"
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe(32))


@contextmanager
def db():
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=8) as conn:
        yield conn


def initialize():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recruiters (
                id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                username text NOT NULL UNIQUE, password_hash text NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                digest text PRIMARY KEY,
                recruiter bigint REFERENCES recruiters(id) ON DELETE CASCADE NOT NULL,
                expires timestamptz NOT NULL
            );
            CREATE TABLE IF NOT EXISTS favorites (
                recruiter bigint REFERENCES recruiters(id) ON DELETE CASCADE,
                player integer NOT NULL, PRIMARY KEY(recruiter, player)
            );
            CREATE TABLE IF NOT EXISTS attempts (
                username text PRIMARY KEY, n integer NOT NULL, until_at timestamptz NOT NULL
            );
        """)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def identity(request):
    token = request.cookies.get(COOKIE)
    if not token:
        return None
    with db() as conn:
        return conn.execute("""
            SELECT r.id, r.username FROM sessions s JOIN recruiters r ON r.id=s.recruiter
            WHERE s.digest=%s AND s.expires > now()
        """, (digest(token),)).fetchone()


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


@router.post("/login")
def login(body: Login, response: Response, request: Request):
    name = body.username.strip().lower()
    with db() as conn:
        conn.execute("DELETE FROM attempts WHERE until_at <= now()")
        conn.execute("DELETE FROM sessions WHERE expires <= now()")
        for key, limit in [(name, 8), ("*global*", 80)]:
            n = conn.execute("""
                INSERT INTO attempts VALUES (%s,1,now()+interval '10 minutes')
                ON CONFLICT(username) DO UPDATE SET n=attempts.n+1 RETURNING n
            """, (key,)).fetchone()[0]
            if n > limit:
                raise HTTPException(429, "Réessayez dans dix minutes.")
        user = conn.execute("SELECT id,password_hash FROM recruiters WHERE username=%s",
                            (name,)).fetchone()
    try:
        hasher.verify(user[1] if user else dummy, body.password)
    except VerifyMismatchError:
        raise HTTPException(401, "Identifiants incorrects.") from None
    if not user:
        raise HTTPException(401)
    token = secrets.token_urlsafe(32)
    with db() as conn:
        conn.execute("DELETE FROM attempts WHERE username=%s", (name,))
        conn.execute("DELETE FROM sessions WHERE digest=%s",
                     (digest(request.cookies.get(COOKIE, "")),))
        conn.execute("INSERT INTO sessions VALUES (%s,%s,now()+interval '12 hours')",
                     (digest(token), user[0]))
    response.set_cookie(COOKIE, token, secure=True, httponly=True, samesite="lax",
                        max_age=43200, path="/")
    return {"ok": True}


@router.post("/logout")
def logout(request: Request, response: Response):
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE digest=%s",
                     (digest(request.cookies.get(COOKIE, "")),))
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="lax")
    return {"ok": True}


@router.get("/me")
def me(request: Request):
    user = identity(request)
    if not user:
        return {"username": None}
    with db() as conn:
        ids = conn.execute("SELECT player FROM favorites WHERE recruiter=%s", (user[0],))
        return {"username": user[1], "favorites": [r[0] for r in ids]}


class Favorite(BaseModel):
    player: int = Field(gt=0, le=2147483647)
    saved: bool


@router.post("/favorite")
def favorite(body: Favorite, request: Request):
    user = identity(request)
    if not user:
        raise HTTPException(401)
    with db() as conn:
        query = ("INSERT INTO favorites VALUES (%s,%s) ON CONFLICT DO NOTHING"
                 if body.saved else "DELETE FROM favorites WHERE recruiter=%s AND player=%s")
        conn.execute(query, (user[0], body.player))
    return {"ok": True}


def provision(name, password):
    if not 12 <= len(password) <= 256 or not 1 <= len(name) <= 64 or name == "*global*":
        raise ValueError("Identifiant de 1 à 64 caractères et mot de passe de 12 à 256 caractères.")
    with db() as conn:
        uid = conn.execute("""
            INSERT INTO recruiters(username,password_hash) VALUES (%s,%s)
            ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash
            RETURNING id
        """, (name, hasher.hash(password))).fetchone()[0]
        conn.execute("DELETE FROM sessions WHERE recruiter=%s", (uid,))
        conn.execute("DELETE FROM attempts WHERE username=%s", (name,))


if __name__ == "__main__":
    name = sys.argv[1].strip().lower()
    password = getpass.getpass("Nouveau mot de passe (12 caractères minimum) : ")
    if password != getpass.getpass("Confirmer : "):
        sys.exit("Mots de passe différents")
    provision(name, password)
    print("Compte enregistré. Sessions précédentes révoquées.")

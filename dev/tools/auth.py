#!/usr/bin/env python3
"""auth : gestion des sessions, cookies et authentification de La Citadelle.

Extrait de login_server.py. Aucun import circulaire : ce module ne dépend
que de la stdlib et de citadelle_memory.
"""

from __future__ import annotations

import hmac
import ipaddress
import re
import secrets
import sqlite3
import ssl
import time
from http import HTTPStatus
from http.cookies import SimpleCookie
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse
from datetime import datetime, timezone

import citadelle_memory
from citadelle_memory import (
    DB_PATH as MEMORY_DB_PATH,
    generate_strong_password,
    hash_password,
    verify_password,
)

SESSION_COOKIE_NAME = "lacitadelle_session"
SESSION_TTL_SECONDS = 86400
HTTP_TIMEOUT = 120
SQLITE_TIMEOUT = 5.0

EXEMPT_PATHS_WHEN_MUST_CHANGE = {
    "/change-password",
    "/logout",
    "/login",
    "/register",
    "/style.css",
    "/chat.js",
    "/vendor/marked.umd.js",
    "/vendor/purify.min.js",
    "/login.html",
    "/register.html",
    "/change-password.html",
}

# Le contenu est perdu au redémarrage du proxy, conformément au contrat V2.
SESSIONS: dict[str, int] = {}
MUST_CHANGE: dict[str, bool] = {}
SESSION_EXPIRY: dict[str, float] = {}
CSRF_TOKENS: dict[str, str] = {}


class LoginError(Exception):
    """Erreur attendue du serveur de login."""


def generate_temp_password() -> str:
    """Génère un mot de passe temporaire cryptographiquement sûr de 16 caractères."""
    return generate_strong_password(16)


def _get_db_connection() -> sqlite3.Connection:
    """Ouvre une connexion SQLite à memory.db (configurable pour tests)."""
    path = citadelle_memory.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=SQLITE_TIMEOUT)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_session_token(user_id: int, must_change: bool = False) -> str:
    """Crée un token opaque et remplace l'ancien token de l'utilisateur."""
    for existing_token, existing_user_id in list(SESSIONS.items()):
        if existing_user_id == user_id:
            revoke_session(existing_token)
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = user_id
    MUST_CHANGE[token] = must_change
    SESSION_EXPIRY[token] = time.time() + SESSION_TTL_SECONDS
    CSRF_TOKENS[token] = secrets.token_urlsafe(32)
    return token


def is_session_valid(token: str | None) -> bool:
    """Vérifie que le token existe et n'a pas expiré côté serveur."""
    if token is None:
        return False
    if token not in SESSIONS:
        revoke_session(token)
        return False
    if SESSION_EXPIRY.get(token, 0) <= time.time():
        revoke_session(token)
        return False
    return True


def get_user_from_token(token: str | None) -> int | None:
    """Retourne le user_id associé au token, ou None si le token est invalide."""
    if not is_session_valid(token):
        return None
    return SESSIONS.get(token)


def revoke_session(token: str) -> None:
    """Révoque un token de session."""
    SESSIONS.pop(token, None)
    MUST_CHANGE.pop(token, None)
    SESSION_EXPIRY.pop(token, None)
    CSRF_TOKENS.pop(token, None)


def csrf_token_for_session(token: str | None) -> str | None:
    """Retourne le token CSRF d'une session valide."""
    if token is None or not is_session_valid(token):
        return None
    return CSRF_TOKENS.get(token)


def read_cookie_token(handler: Any) -> str | None:
    """Extrait le token de session depuis les cookies de la requête."""
    cookie_header = handler.headers.get("Cookie")
    if not cookie_header:
        return None
    cookie = SimpleCookie()
    try:
        cookie.load(cookie_header)
    except Exception:
        return None
    morsel = cookie.get(SESSION_COOKIE_NAME)
    if morsel is None:
        return None
    return morsel.value or None


def request_is_https(handler: Any) -> bool:
    """Détecte HTTPS direct ou derrière le proxy Caddy local."""
    if getattr(handler.server, "ssl", False) or isinstance(
        handler.connection,
        ssl.SSLSocket,
    ):
        return True
    try:
        remote_ip = ipaddress.ip_address(handler.client_address[0])
    except ValueError:
        return False
    if not remote_ip.is_loopback:
        return False
    forwarded_proto = handler.headers.get("X-Forwarded-Proto", "")
    return forwarded_proto.split(",", 1)[0].strip().lower() == "https"


def set_cookie_token(handler: Any, token: str) -> None:
    """Envoie le cookie de session HTTP-only, SameSite=Strict et Path=/."""
    cookie = SimpleCookie()
    cookie[SESSION_COOKIE_NAME] = token
    cookie[SESSION_COOKIE_NAME]["httponly"] = True
    cookie[SESSION_COOKIE_NAME]["samesite"] = "Strict"
    cookie[SESSION_COOKIE_NAME]["path"] = "/"
    cookie[SESSION_COOKIE_NAME]["max-age"] = SESSION_TTL_SECONDS
    if request_is_https(handler):
        cookie[SESSION_COOKIE_NAME]["secure"] = True
    handler.send_header("Set-Cookie", cookie[SESSION_COOKIE_NAME].OutputString())


def clear_cookie_token(handler: Any) -> None:
    """Expire le cookie de session."""
    cookie = SimpleCookie()
    cookie[SESSION_COOKIE_NAME] = ""
    cookie[SESSION_COOKIE_NAME]["max-age"] = 0
    cookie[SESSION_COOKIE_NAME]["httponly"] = True
    cookie[SESSION_COOKIE_NAME]["samesite"] = "Strict"
    cookie[SESSION_COOKIE_NAME]["path"] = "/"
    if request_is_https(handler):
        cookie[SESSION_COOKIE_NAME]["secure"] = True
    handler.send_header("Set-Cookie", cookie[SESSION_COOKIE_NAME].OutputString())


def get_authenticated_user_id(handler: Any) -> int | None:
    """Retourne le user_id si le cookie est valide, sinon None."""
    token = read_cookie_token(handler)
    return get_user_from_token(token)


def get_active_username(user_id: int) -> str | None:
    """Retourne le nom du compte actif associé à une session authentifiée."""
    conn = _get_db_connection()
    try:
        user = conn.execute(
            "SELECT username FROM users WHERE id = ? AND is_active = 1",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    return user["username"] if user is not None else None


def must_change_required(token: str | None) -> bool:
    """Indique si le token est restreint au changement de mot de passe."""
    return MUST_CHANGE.get(token, False) if is_session_valid(token) else False


def check_must_change_gate(
    handler: Any,
    token: str | None,
    path: str,
) -> bool:
    """Bloque les routes d'une session qui doit changer son mot de passe."""
    from http import HTTPStatus

    if token is not None and not is_session_valid(token):
        token = None
    if path in EXEMPT_PATHS_WHEN_MUST_CHANGE or not must_change_required(token):
        return False
    if path.startswith("/api/"):
        error_response(
            handler,
            "Changement de mot de passe requis",
            HTTPStatus.FORBIDDEN,
        )
    else:
        redirect(handler, "/change-password")
    return True


def redirect(handler: Any, location: str) -> None:
    """Envoie une redirection HTTP 302."""
    handler.send_response(HTTPStatus.FOUND)
    handler.send_header("Location", location)
    handler.end_headers()


def json_response(
    handler: Any,
    data: Any,
    status: int = HTTPStatus.OK,
) -> None:
    """Envoie une réponse JSON."""
    import json

    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def error_response(
    handler: Any,
    message: str,
    status: int = HTTPStatus.BAD_REQUEST,
) -> None:
    """Envoie une erreur JSON."""
    json_response(handler, {"error": message}, status)


USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_-]{3,50}$")


def _read_post_body(handler: Any, content_length: int) -> bytes:
    """Lit le corps POST, en réutilisant le buffer déjà lu par le handler."""
    body = getattr(handler, "_post_body", None)
    if isinstance(body, bytes):
        return body
    return handler.rfile.read(content_length)


def handle_post_login(handler: Any) -> None:
    """POST /login : vérifie le mot de passe et ouvre une session."""
    from security import (
        clear_login_failures,
        login_rate_limit_remaining,
        record_login_failure,
        rate_limit_response,
    )

    retry_after = login_rate_limit_remaining(handler)
    if retry_after is not None:
        rate_limit_response(handler, retry_after)
        return
    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    if content_length <= 0 or content_length > 4096:
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    raw_body = _read_post_body(handler, content_length).decode(
        "utf-8", errors="replace"
    )
    params = parse_qs(raw_body)
    username = params.get("username", [""])[0].strip()
    password = params.get("password", [""])[0]
    if not username or not password:
        record_login_failure(handler)
        error_response(handler, "Identifiants invalides", HTTPStatus.UNAUTHORIZED)
        return

    conn = _get_db_connection()
    try:
        row = conn.execute(
            "SELECT id, password_hash, is_active, must_change_password "
            "FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        if (
            row is None
            or row["is_active"] != 1
            or not verify_password(password, row["password_hash"])
        ):
            record_login_failure(handler)
            error_response(handler, "Identifiants invalides", HTTPStatus.UNAUTHORIZED)
            return
        user_id = int(row["id"])
        must_change = bool(row["must_change_password"])
        conn.execute(
            "UPDATE users SET last_login_at = ? WHERE id = ?",
            (datetime.now(timezone.utc).isoformat(), user_id),
        )
        conn.commit()
    finally:
        conn.close()

    clear_login_failures(handler)
    token = create_session_token(user_id, must_change=must_change)
    handler.send_response(HTTPStatus.FOUND)
    set_cookie_token(handler, token)
    handler.send_header(
        "Location",
        "/change-password" if must_change else "/",
    )
    handler.end_headers()


def handle_post_register(handler: Any) -> None:
    """POST /register : crée un utilisateur et redirige vers /login."""
    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    if content_length <= 0 or content_length > 4096:
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    raw_body = _read_post_body(handler, content_length).decode(
        "utf-8", errors="replace"
    )
    params = parse_qs(raw_body)
    username = params.get("username", [""])[0].strip()
    password = params.get("password", [""])[0]
    password_confirm = params.get("password_confirm", [""])[0]

    if not USERNAME_REGEX.fullmatch(username):
        error_response(
            handler,
            "Nom d'utilisateur invalide",
            HTTPStatus.BAD_REQUEST,
        )
        return
    if len(password) < 8:
        error_response(
            handler,
            "Mot de passe trop court (min 8)",
            HTTPStatus.BAD_REQUEST,
        )
        return
    if password != password_confirm:
        error_response(handler, "Mots de passe différents", HTTPStatus.BAD_REQUEST)
        return

    conn = _get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute(
            "SELECT 1 FROM users WHERE username = ? LIMIT 1",
            (username,),
        ).fetchone():
            error_response(handler, "Nom déjà utilisé", HTTPStatus.BAD_REQUEST)
            return
        has_admin = conn.execute(
            "SELECT 1 FROM users WHERE role = 'admin' LIMIT 1"
        ).fetchone()
        role = "user" if has_admin else "admin"
        conn.execute(
            "INSERT INTO users "
            "(username, password_hash, role, is_active, "
            "must_change_password, created_at, last_login_at) "
            "VALUES (?, ?, ?, 1, 0, ?, NULL)",
            (
                username,
                hash_password(password),
                role,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()
    finally:
        conn.close()

    redirect(handler, "/login")


def handle_post_change_password(handler: Any) -> None:
    """POST /change-password : vérifie et remplace le mot de passe."""
    token = read_cookie_token(handler)
    user_id = get_user_from_token(token) if token else None
    if token is None or user_id is None:
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return
    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    if content_length <= 0 or content_length > 4096:
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    raw_body = _read_post_body(handler, content_length).decode(
        "utf-8", errors="replace"
    )
    params = parse_qs(raw_body)
    old_password = params.get("old_password", [""])[0]
    new_password = params.get("new_password", [""])[0]
    new_password_confirm = params.get("new_password_confirm", [""])[0]

    if len(new_password) < 8:
        error_response(
            handler,
            "Mot de passe trop court (min 8)",
            HTTPStatus.BAD_REQUEST,
        )
        return
    if new_password != new_password_confirm:
        error_response(handler, "Mots de passe différents", HTTPStatus.BAD_REQUEST)
        return
    if new_password == old_password:
        error_response(
            handler,
            "Nouveau mot de passe identique à l'ancien",
            HTTPStatus.BAD_REQUEST,
        )
        return

    conn = _get_db_connection()
    try:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if row is None or not verify_password(old_password, row["password_hash"]):
            error_response(
                handler,
                "Ancien mot de passe incorrect",
                HTTPStatus.UNAUTHORIZED,
            )
            return
        conn.execute(
            "UPDATE users SET password_hash = ?, must_change_password = 0 "
            "WHERE id = ?",
            (hash_password(new_password), user_id),
        )
        conn.commit()
    finally:
        conn.close()

    MUST_CHANGE[token] = False
    redirect(handler, "/")


def handle_post_logout(handler: Any) -> None:
    """POST /logout : révoque la session et expire le cookie."""
    token = read_cookie_token(handler)
    if token:
        revoke_session(token)
    handler.send_response(HTTPStatus.FOUND)
    clear_cookie_token(handler)
    handler.send_header("Location", "/login")
    handler.end_headers()

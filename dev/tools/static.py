#!/usr/bin/env python3
"""static : service des fichiers statiques et pages de l'UI La Citadelle.

Extrait de login_server.py. Dépend de auth (cookies CSRF) et citadelle_memory
uniquement pour les préférences affichées.
"""

from __future__ import annotations

from http import HTTPStatus
from pathlib import Path
from typing import Any

import citadelle_memory
from citadelle_memory import (
    DB_PATH as MEMORY_DB_PATH,
    create_session_for_user,
    list_sessions_for_user,
)
from auth import (
    SESSION_COOKIE_NAME,
    _get_db_connection,
    _read_post_body,
    csrf_token_for_session,
    error_response,
    get_authenticated_user_id,
    json_response,
    read_cookie_token,
)

TOOLS_DIR = Path(__file__).resolve().parent
WEB_DIR = TOOLS_DIR / "web"


def redirect(handler: Any, location: str) -> None:
    """Envoie une redirection HTTP 302."""
    handler.send_response(HTTPStatus.FOUND)
    handler.send_header("Location", location)
    handler.end_headers()


def serve_static(handler: Any, filename: str) -> None:
    """Sert un fichier statique depuis WEB_DIR."""
    web_dir_resolved = WEB_DIR.resolve()
    try:
        file_path = (WEB_DIR / filename).resolve()
    except (OSError, ValueError):
        handler.send_error(HTTPStatus.NOT_FOUND)
        return
    if not file_path.is_relative_to(web_dir_resolved):
        handler.send_error(HTTPStatus.FORBIDDEN)
        return
    if not file_path.is_file():
        handler.send_error(HTTPStatus.NOT_FOUND)
        return
    content = file_path.read_bytes()
    content_type = {
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
    }.get(file_path.suffix, "application/octet-stream")
    if file_path.suffix == ".html":
        token = csrf_token_for_session(read_cookie_token(handler))
        if isinstance(token, str) and token:
            content = content.replace(
                b"{{CSRF_TOKEN}}",
                token.encode("ascii"),
            )
    handler.send_response(HTTPStatus.OK)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(content)))
    if file_path.suffix == ".html":
        handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(content)


def handle_get_login(handler: Any) -> None:
    """GET /login : affiche la page de login."""
    serve_static(handler, "login.html")


def handle_get_register(handler: Any) -> None:
    """GET /register : affiche la page d'inscription."""
    serve_static(handler, "register.html")


def handle_get_change_password(handler: Any) -> None:
    """GET /change-password : affiche le formulaire de changement."""
    serve_static(handler, "change-password.html")


def handle_get_settings(handler: Any) -> None:
    """GET /settings : affiche les réglages de l'utilisateur connecté."""
    from auth import get_authenticated_user_id

    if get_authenticated_user_id(handler) is None:
        redirect(handler, "/login")
        return
    serve_static(handler, "settings.html")


def handle_get_index(handler: Any) -> None:
    """GET / : affiche le chat authentifié ou redirige vers le login."""
    from auth import get_authenticated_user_id

    if get_authenticated_user_id(handler) is None:
        redirect(handler, "/login")
        return
    serve_static(handler, "chat.html")


def handle_get_admin(handler: Any) -> None:
    """GET /admin : sert la vue admin en lecture seule."""
    from admin import require_admin

    if require_admin(handler) is None:
        return
    serve_static(handler, "admin.html")


def handle_get_diagnostic(handler: Any) -> None:
    """GET /diagnostic : sert la page diagnostic aux administrateurs."""
    from admin import require_admin

    if require_admin(handler) is None:
        return
    serve_static(handler, "diagnostic.html")


def handle_get_api_me(handler: Any) -> None:
    """GET /api/me : retourne le nom et le rôle de la session courante."""
    from auth import get_authenticated_user_id, read_cookie_token, revoke_session

    user_id = get_authenticated_user_id(handler)
    if user_id is None:
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return
    token = read_cookie_token(handler)
    conn = _get_db_connection()
    try:
        user = conn.execute(
            "SELECT username, role, is_active FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    if user is None or user["is_active"] != 1:
        if token is not None:
            revoke_session(token)
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return
    json_response(handler, {"username": user["username"], "role": user["role"]})


def handle_get_api_sessions(handler: Any) -> None:
    """GET /api/sessions : liste les sessions de l'utilisateur connecté."""
    user_id = get_authenticated_user_id(handler)
    if user_id is None:
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return
    sessions = list_sessions_for_user(user_id)
    json_response(handler, {"sessions": sessions})


def handle_post_api_sessions(handler: Any) -> None:
    """POST /api/sessions : crée une session pour l'utilisateur connecté."""
    import json as _json

    user_id = get_authenticated_user_id(handler)
    if user_id is None:
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return
    try:
        length = int(handler.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    try:
        body = (
            _json.loads(_read_post_body(handler, length).decode("utf-8"))
            if length
            else {}
        )
    except (_json.JSONDecodeError, UnicodeDecodeError):
        error_response(handler, "Requête JSON invalide", HTTPStatus.BAD_REQUEST)
        return
    if not isinstance(body, dict):
        error_response(handler, "Requête JSON invalide", HTTPStatus.BAD_REQUEST)
        return
    title = body.get("title")
    if title is not None and not isinstance(title, str):
        error_response(handler, "Titre invalide", HTTPStatus.BAD_REQUEST)
        return
    try:
        session_id = create_session_for_user(user_id, title)
    except citadelle_memory.MemoryError as exc:
        error_response(handler, str(exc), HTTPStatus.INTERNAL_SERVER_ERROR)
        return
    json_response(
        handler,
        {"session_id": session_id, "title": title},
        HTTPStatus.CREATED,
    )

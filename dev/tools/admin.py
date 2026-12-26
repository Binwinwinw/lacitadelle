#!/usr/bin/env python3
"""admin : routes d'administration pour La Citadelle.

Extrait de login_server.py. Dépend de auth (sessions), security, settings
(modèle), citadelle_memory (base de données), diagnostic et model_health.
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import citadelle_memory
from citadelle_memory import (
    generate_strong_password,
    get_setting,
    hash_password,
    set_audit_actor,
    set_setting,
)
from auth import (
    SESSION_EXPIRY as AUTH_SESSION_EXPIRY,
    SESSIONS as AUTH_SESSIONS,
    _get_db_connection,
    error_response,
    get_authenticated_user_id,
    json_response,
    read_cookie_token,
    redirect,
    revoke_session,
)
from settings import get_user_role
from diagnostic import (
    LOG_SOURCES,
    get_gpu_status,
    get_llama_gpu_layers,
    get_recent_logs,
    get_runtime_status,
)
import model_health
from security import _read_post_body
from security_log import log_security
from settings import (
    _get_allowed_models,
    _normalized_model_path,
    get_recommended_model,
)

INVALID_GGUF_MESSAGE = (
    "Le fichier GGUF est invalide (inexistant, vide ou mauvaise extension)"
)
MODEL_NOT_ALLOWED_MESSAGE = (
    "Ce modèle n'est pas autorisé. Ajoutez-le dans "
    '"Modèles autorisés" avant de le sélectionner'
)
ADMIN_USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_]{3,30}$")


def require_admin(handler: Any) -> int | None:
    """Retourne l'id de l'utilisateur connecté s'il est administrateur, sinon None.

    Envoie une réponse d'erreur (401 ou 403) quand l'accès est refusé, afin
    que le client ne reste jamais sans réponse.
    """
    user_id = get_authenticated_user_id(handler)
    if user_id is None:
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return None
    conn = _get_db_connection()
    try:
        row = conn.execute(
            "SELECT role FROM users WHERE id = ? AND is_active = 1",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    if row is None or row["role"] != "admin":
        error_response(
            handler,
            "Accès réservé à l'administration",
            HTTPStatus.FORBIDDEN,
        )
        return None
    return user_id


def count_active_admins(conn: sqlite3.Connection) -> int:
    """Retourne le nombre d'administrateurs actifs."""
    return conn.execute(
        "SELECT COUNT(*) FROM users WHERE role = 'admin' AND is_active = 1"
    ).fetchone()[0]


def _capture_user_deletion_rows(
    conn: sqlite3.Connection,
    user_id: int,
) -> tuple[list[tuple[int, int]], list[tuple[int, int, int]]]:
    sessions = [
        (int(row["id"]), int(row["user_id"]))
        for row in conn.execute(
            "SELECT id, user_id FROM sessions WHERE user_id = ?",
            (user_id,),
        ).fetchall()
    ]
    documents = [
        (int(row["id"]), int(row["session_id"]), int(row["user_id"]))
        for row in conn.execute(
            "SELECT id, session_id, user_id FROM conversation_documents "
            "WHERE user_id = ?",
            (user_id,),
        ).fetchall()
    ]
    return sessions, documents


def _log_deleted_user_rows(
    sessions: list[tuple[int, int]],
    documents: list[tuple[int, int, int]],
) -> None:
    for document_id, session_id, user_id in documents:
        citadelle_memory.log_deleted_conversation_document(
            document_id,
            session_id,
            user_id,
        )
    for session_id, user_id in sessions:
        citadelle_memory.log_deleted_session(session_id, user_id)


def _revoke_sessions_for_user(user_id: int) -> None:
    for token, session_user_id in list(AUTH_SESSIONS.items()):
        if session_user_id == user_id:
            revoke_session(token)


def handle_get_api_settings_model(handler: Any) -> None:
    """GET /api/settings/model : retourne le chemin du modèle aux admins."""
    if require_admin(handler) is None:
        return
    try:
        model_path = get_setting(
            "current_model_path",
            db_path=citadelle_memory.DB_PATH,
        )
        recommended_model_path = get_recommended_model()
    except (sqlite3.Error, ValueError) as exc:
        sys.stderr.write(
            "[model] Model path setting could not be read "
            f"({type(exc).__name__})\n"
        )
        error_response(
            handler,
            "Impossible de lire la configuration du modèle",
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )
        return
    json_response(
        handler,
        {
            "current_model_path": model_path,
            "recommended_model_path": recommended_model_path,
        },
    )


def handle_get_api_settings_allowed_models(
    handler: Any,
) -> None:
    """GET /api/settings/allowed_models : liste les modèles autorisés."""
    if require_admin(handler) is None:
        return
    try:
        models = _get_allowed_models()
    except (sqlite3.Error, ValueError) as exc:
        sys.stderr.write(
            "[model] Allowed model list could not be read "
            f"({type(exc).__name__})\n"
        )
        error_response(
            handler,
            "Impossible de lire la liste des modèles autorisés",
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )
        return
    json_response(handler, {"models": models})


def handle_post_api_settings_allowed_models(
    handler: Any,
) -> None:
    """POST /api/settings/allowed_models : remplace la liste autorisée."""
    if require_admin(handler) is None:
        return
    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
        payload = json.loads(
            _read_post_body(handler, content_length).decode("utf-8")
        )
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        error_response(handler, "Requête JSON invalide", HTTPStatus.BAD_REQUEST)
        return
    if not isinstance(payload, dict) or not isinstance(
        payload.get("models"), list
    ):
        error_response(
            handler,
            "models doit être une liste de chemins GGUF",
            HTTPStatus.BAD_REQUEST,
        )
        return

    models: list[str] = []
    seen_paths: set[str] = set()
    for model_path in payload["models"]:
        if not isinstance(model_path, str) or not model_path.strip():
            error_response(
                handler,
                "Chaque modèle doit être un fichier GGUF valide",
                HTTPStatus.BAD_REQUEST,
            )
            return
        raw_path = model_path.strip()
        try:
            path = Path(raw_path).expanduser().resolve(strict=True)
        except (OSError, RuntimeError):
            error_response(
                handler,
                f"« {raw_path} » n'est pas un fichier GGUF valide : le fichier est introuvable",
                HTTPStatus.BAD_REQUEST,
            )
            return
        if path.suffix.lower() != ".gguf":
            error_response(
                handler,
                f"« {raw_path} » n'est pas un fichier GGUF valide : l'extension doit être .gguf",
                HTTPStatus.BAD_REQUEST,
            )
            return
        if not path.is_file():
            error_response(
                handler,
                f"« {raw_path} » n'est pas un fichier GGUF valide : ce n'est pas un fichier",
                HTTPStatus.BAD_REQUEST,
            )
            return
        if path.stat().st_size <= 0:
            error_response(
                handler,
                f"« {raw_path} » n'est pas un fichier GGUF valide : le fichier est vide",
                HTTPStatus.BAD_REQUEST,
            )
            return
        resolved_path = str(path)
        normalized_path = _normalized_model_path(resolved_path)
        if normalized_path not in seen_paths:
            models.append(resolved_path)
            seen_paths.add(normalized_path)

    try:
        set_setting("allowed_models", json.dumps(models), db_path=citadelle_memory.DB_PATH)
    except sqlite3.Error as exc:
        sys.stderr.write(
            "[model] Allowed model list could not be saved "
            f"({type(exc).__name__})\n"
        )
        error_response(
            handler,
            "Impossible d'enregistrer la liste des modèles autorisés",
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )
        return
    json_response(handler, {"models": models})


def handle_get_api_admin_users(handler: Any) -> None:
    """GET /api/admin/users : liste les comptes sans données secrètes."""
    if require_admin(handler) is None:
        return
    conn = _get_db_connection()
    try:
        users = [
            dict(row)
            for row in conn.execute(
                "SELECT id, username, role, is_active, must_change_password, "
                "created_at, last_login_at FROM users ORDER BY id"
            ).fetchall()
        ]
    finally:
        conn.close()
    json_response(
        handler,
        {
            "users": users,
            "summary": {
                "user_count": len(users),
                "active_admins": sum(
                    user["role"] == "admin" and user["is_active"] == 1
                    for user in users
                ),
                "disabled_users": sum(user["is_active"] != 1 for user in users),
            },
        },
    )


def handle_get_api_logs_tail(handler: Any) -> None:
    """Retourne les dernières métriques accessibles au compte authentifié."""
    from auth import get_authenticated_user_id

    user_id = get_authenticated_user_id(handler)
    if user_id is None:
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return

    role = get_user_role(user_id)
    if role is None:
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return

    requested_lines = parse_qs(urlparse(handler.path).query).get("lines", ["50"])[0]
    try:
        lines = int(requested_lines)
    except ValueError:
        lines = 50
    lines = max(1, min(lines, 500))

    query = (
        "SELECT im.id, im.timestamp, u.username, s.title AS session_title, "
        "im.model_name, im.duration_ms, im.status, im.prompt_tokens, "
        "im.completion_tokens, im.finish_reason, im.thinking, "
        "im.max_tokens, im.stream, im.response_chars, im.interrupted, "
        "im.suspected_loop, im.error_category, im.reasoning_chars, "
        "im.has_document "
        "FROM inference_metrics AS im "
        "JOIN users AS u ON u.id = im.user_id "
        "LEFT JOIN sessions AS s ON s.id = im.session_id "
    )
    params: tuple[int, ...]
    if role == "admin":
        params = (lines,)
    else:
        query += "WHERE im.user_id = ? "
        params = (user_id, lines)
    query += "ORDER BY im.timestamp DESC, im.id DESC LIMIT ?"

    conn = _get_db_connection()
    try:
        logs = [
            dict(row)
            for row in conn.execute(query, params).fetchall()
        ]
    finally:
        conn.close()
    json_response(handler, {"logs": logs})


def handle_get_api_indicators(handler: Any) -> None:
    """Retourne les indicateurs d'inférence de la fenêtre sélectionnée."""
    from auth import get_authenticated_user_id

    user_id = get_authenticated_user_id(handler)
    if user_id is None:
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return

    role = get_user_role(user_id)
    if role is None:
        error_response(handler, "Non authentifié", HTTPStatus.UNAUTHORIZED)
        return

    requested_window = parse_qs(urlparse(handler.path).query).get(
        "window",
        ["24h"],
    )[0]
    window_seconds = {
        "24h": 24 * 60 * 60,
        "7d": 7 * 24 * 60 * 60,
        "30d": 30 * 24 * 60 * 60,
    }
    if requested_window not in window_seconds:
        requested_window = "24h"
    cutoff = (
        datetime.now(timezone.utc)
        - timedelta(seconds=window_seconds[requested_window])
    ).isoformat()

    query = (
        "SELECT duration_ms, status, completion_tokens "
        "FROM inference_metrics WHERE timestamp >= ?"
    )
    params: tuple[Any, ...] = (cutoff,)
    if role != "admin":
        query += " AND user_id = ?"
        params = (cutoff, user_id)

    conn = _get_db_connection()
    try:
        rows = conn.execute(query, params).fetchall()
    finally:
        conn.close()

    durations = [row["duration_ms"] for row in rows]
    ordered_durations = sorted(durations)
    total = len(rows)
    errors = sum(row["status"] != "ok" for row in rows)
    token_rows = [
        row for row in rows
        if (
            row["status"] == "ok"
            and row["completion_tokens"] is not None
            and row["duration_ms"] > 0
        )
    ]
    token_duration_ms = sum(row["duration_ms"] for row in token_rows)
    tokens_per_second = (
        round(
            sum(row["completion_tokens"] for row in token_rows)
            / (token_duration_ms / 1000),
            2,
        )
        if token_duration_ms
        else None
    )

    now = time.time()
    active_sessions = sum(
        token in AUTH_SESSIONS
        and expiry > now
        and (role == "admin" or AUTH_SESSIONS[token] == user_id)
        for token, expiry in AUTH_SESSION_EXPIRY.items()
    )
    average_duration = (
        round(sum(durations) / total, 1)
        if total
        else 0
    )
    p95_duration = (
        ordered_durations[math.ceil(0.95 * total) - 1]
        if total
        else 0
    )

    json_response(
        handler,
        {
            "window": requested_window,
            "total_inferences": total,
            "tokens_per_second_avg": tokens_per_second,
            "latency_avg_ms": average_duration,
            "latency_p95_ms": p95_duration,
            "error_rate": round(errors / total, 3) if total else 0,
            "active_sessions": active_sessions,
            "avg_time_per_request_ms": average_duration,
        },
    )


def handle_get_api_diagnostic(handler: Any) -> None:
    """GET /api/diagnostic : retourne l'état GPU et llamafile aux admins."""
    if require_admin(handler) is None:
        return
    try:
        status = {
            "gpu": get_gpu_status(),
            "llama_layers": get_llama_gpu_layers(),
            "runtime": get_runtime_status(),
        }
    except Exception as exc:
        sys.stderr.write(
            f"[diagnostic] Échec interne ({type(exc).__name__})\n"
        )
        error_response(
            handler,
            "Erreur interne lors du diagnostic",
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )
        return
    json_response(handler, status)


def handle_get_api_diagnostic_logs(handler: Any) -> None:
    """GET /api/diagnostic/logs : retourne un tail filtré réservé aux admins."""
    if require_admin(handler) is None:
        return

    params = parse_qs(urlparse(handler.path).query)
    source = params.get("source", [""])[0]
    raw_lines = params.get("lines", ["100"])[0]
    try:
        lines = int(raw_lines)
    except ValueError:
        error_response(
            handler,
            "Paramètre lines invalide",
            HTTPStatus.BAD_REQUEST,
        )
        return
    if source not in LOG_SOURCES or not 1 <= lines <= 1000:
        error_response(
            handler,
            "Paramètres source ou lines invalides",
            HTTPStatus.BAD_REQUEST,
        )
        return

    try:
        recent_logs = get_recent_logs(source, lines)
    except Exception as exc:
        sys.stderr.write(
            f"[diagnostic] Échec lecture des logs ({type(exc).__name__})\n"
        )
        error_response(
            handler,
            "Erreur interne lors de la lecture des logs",
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )
        return
    json_response(handler, {"source": source, "lines": recent_logs})


def _handle_admin_model_generic(
    handler: Any,
    *,
    path_key: str = "model_path",
    path_required_message: str = "model_path requis",
    not_allowed_status: int = HTTPStatus.BAD_REQUEST,
    success_message: str = (
        "Chemin enregistré. Le modèle sera chargé après le test "
        "de chargement et le redémarrage du lot 11d."
    ),
) -> None:
    """Valide et stocke un chemin de modèle whitelisté."""
    admin_id = require_admin(handler)
    if admin_id is None:
        return

    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
        payload = json.loads(
            _read_post_body(handler, content_length).decode("utf-8")
        )
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        error_response(handler, "Requête JSON invalide", HTTPStatus.BAD_REQUEST)
        return
    if not isinstance(payload, dict):
        error_response(handler, "Requête JSON invalide", HTTPStatus.BAD_REQUEST)
        return

    model_path = payload.get(path_key)
    if not isinstance(model_path, str) or not model_path.strip():
        error_response(
            handler,
            path_required_message,
            HTTPStatus.BAD_REQUEST,
        )
        return

    try:
        path = Path(model_path.strip()).expanduser().resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        error_response(
            handler,
            INVALID_GGUF_MESSAGE,
            HTTPStatus.BAD_REQUEST,
        )
        return
    if path.suffix.lower() != ".gguf":
        error_response(
            handler,
            INVALID_GGUF_MESSAGE,
            HTTPStatus.BAD_REQUEST,
        )
        return
    try:
        if not path.is_file():
            error_response(
                handler,
                INVALID_GGUF_MESSAGE,
                HTTPStatus.BAD_REQUEST,
            )
            return
        size_bytes = path.stat().st_size
    except OSError:
        error_response(
            handler,
            INVALID_GGUF_MESSAGE,
            HTTPStatus.BAD_REQUEST,
        )
        return
    if size_bytes <= 0:
        error_response(
            handler,
            INVALID_GGUF_MESSAGE,
            HTTPStatus.BAD_REQUEST,
        )
        return

    try:
        allowed_models = _get_allowed_models()
    except (sqlite3.Error, ValueError) as exc:
        sys.stderr.write(
            "[model] Allowed model list could not be read "
            f"({type(exc).__name__})\n"
        )
        error_response(
            handler,
            "Impossible de lire la liste des modèles autorisés",
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )
        return
    if not allowed_models:
        error_response(
            handler,
            "Aucun modèle autorisé",
            HTTPStatus.BAD_REQUEST,
        )
        return
    if _normalized_model_path(str(path)) not in {
        _normalized_model_path(allowed_path)
        for allowed_path in allowed_models
    }:
        error_response(
            handler,
            MODEL_NOT_ALLOWED_MESSAGE,
            not_allowed_status,
        )
        return

    try:
        try:
            previous_mirror = model_health.CURRENT_MODEL_FILE.read_bytes()
        except FileNotFoundError:
            previous_mirror = None

        conn = _get_db_connection()
        mirror_write_started = False
        try:
            conn.execute("BEGIN IMMEDIATE")
            admin = conn.execute(
                "SELECT username FROM users WHERE id = ?",
                (admin_id,),
            ).fetchone()
            if admin is None:
                raise sqlite3.DatabaseError("Admin account no longer exists")
            admin_username = admin["username"]
            row = conn.execute(
                "SELECT value FROM settings WHERE key = ?",
                ("current_model_path",),
            ).fetchone()
            previous_model_path = row["value"] if row is not None else None
            timestamp = datetime.now(timezone.utc).isoformat()

            if previous_model_path and previous_model_path != str(path):
                conn.execute(
                    "INSERT INTO settings (key, value, updated_at) "
                    "VALUES (?, ?, ?) "
                    "ON CONFLICT(key) DO UPDATE SET "
                    "value = excluded.value, "
                    "updated_at = excluded.updated_at",
                    ("previous_model_path", previous_model_path, timestamp),
                )
            elif previous_model_path is None:
                conn.execute(
                    "DELETE FROM settings WHERE key = ?",
                    ("previous_model_path",),
                )
            conn.execute(
                "INSERT INTO settings (key, value, updated_at) "
                "VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET "
                "value = excluded.value, "
                "updated_at = excluded.updated_at",
                ("current_model_path", str(path), timestamp),
            )

            model_health.CURRENT_MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
            mirror_write_started = True
            model_health.CURRENT_MODEL_FILE.write_text(str(path) + "\n", encoding="utf-8")
            conn.commit()
        except (OSError, sqlite3.Error):
            conn.rollback()
            if mirror_write_started:
                try:
                    if previous_mirror is None:
                        model_health.CURRENT_MODEL_FILE.unlink(missing_ok=True)
                    else:
                        model_health.CURRENT_MODEL_FILE.write_bytes(previous_mirror)
                except OSError as restore_exc:
                    sys.stderr.write(
                        "[model] Model path mirror rollback failed "
                        f"({type(restore_exc).__name__})\n"
                    )
            raise
        finally:
            conn.close()
    except (OSError, sqlite3.Error) as exc:
        sys.stderr.write(
            "[model] Model path configuration was not saved "
            f"({type(exc).__name__})\n"
        )
        error_response(
            handler,
            "Impossible d'enregistrer le chemin du modèle",
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )
        return

    sys.stderr.write(
        f"[security] Changement modele: {admin_username} -> {path}\n"
    )
    log_security(
        "Changement modele",
        f"{admin_username} -> {path}",
    )
    json_response(
        handler,
        {
            "model_path": str(path),
            "size_bytes": size_bytes,
            "applied": True,
            "message": success_message,
        },
    )


def handle_post_api_workflow_run(handler: Any) -> None:
    """POST /api/workflow/run : exécute un workflow local pour un admin."""
    if require_admin(handler) is None:
        return
    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
        payload = json.loads(
            _read_post_body(handler, content_length).decode("utf-8")
        )
    except (ValueError, UnicodeDecodeError):
        error_response(handler, "Requête JSON invalide", HTTPStatus.BAD_REQUEST)
        return
    if not isinstance(payload, dict):
        error_response(handler, "Requête JSON invalide", HTTPStatus.BAD_REQUEST)
        return

    workflow_name = payload.get("workflow")
    path = payload.get("path")
    prompt = payload.get("prompt")
    if (
        not isinstance(workflow_name, str)
        or not workflow_name.strip()
        or not isinstance(path, str)
        or not path.strip()
        or not isinstance(prompt, str)
        or not prompt.strip()
    ):
        error_response(
            handler,
            "Champs workflow, path et prompt requis",
            HTTPStatus.BAD_REQUEST,
        )
        return

    from workflow_runner import (
        UnknownWorkflowError,
        WorkflowPathError,
        run_workflow_by_name,
    )

    try:
        result = run_workflow_by_name(
            workflow_name.strip(),
            path.strip(),
            prompt,
        )
    except WorkflowPathError as exc:
        error_response(handler, str(exc), HTTPStatus.BAD_REQUEST)
        return
    except UnknownWorkflowError as exc:
        error_response(handler, str(exc), HTTPStatus.NOT_FOUND)
        return
    except Exception as exc:
        sys.stderr.write(
            f"[workflow] Échec interne ({type(exc).__name__})\n"
        )
        error_response(
            handler,
            "Erreur interne lors de l'exécution du workflow",
            HTTPStatus.INTERNAL_SERVER_ERROR,
        )
        return
    json_response(handler, result)


def handle_post_api_admin_model_use(handler: Any) -> None:
    """POST /api/admin/model/use : sélectionne un modèle autorisé."""
    _handle_admin_model_generic(
        handler,
        path_key="path",
        path_required_message="path requis",
        not_allowed_status=HTTPStatus.FORBIDDEN,
        success_message=(
            "Modèle enregistré. Fermez et relancez lancer.bat."
        ),
    )


def handle_post_api_admin_users_create(handler: Any) -> None:
    """POST /api/admin/users : crée un utilisateur avec un mot de passe temporaire."""
    if require_admin(handler) is None:
        return
    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    if content_length <= 0 or content_length > 4096:
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    try:
        payload = json.loads(
            _read_post_body(handler, content_length).decode("utf-8")
        )
    except (UnicodeDecodeError, json.JSONDecodeError):
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    if not isinstance(payload, dict):
        error_response(handler, "Requête invalide", HTTPStatus.BAD_REQUEST)
        return
    username = payload.get("username")
    if not isinstance(username, str):
        error_response(
            handler,
            "Nom d'utilisateur invalide",
            HTTPStatus.BAD_REQUEST,
        )
        return
    username = username.strip()
    if not ADMIN_USERNAME_REGEX.fullmatch(username):
        error_response(
            handler,
            "Nom d'utilisateur invalide",
            HTTPStatus.BAD_REQUEST,
        )
        return

    conn = _get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute(
            "SELECT 1 FROM users WHERE username = ? LIMIT 1",
            (username,),
        ).fetchone():
            error_response(
                handler,
                "Nom d'utilisateur déjà pris",
                HTTPStatus.CONFLICT,
            )
            return
        temp_password = generate_strong_password()
        cursor = conn.execute(
            "INSERT INTO users "
            "(username, password_hash, role, is_active, "
            "must_change_password, created_at, last_login_at) "
            "VALUES (?, ?, 'user', 1, 1, ?, NULL)",
            (
                username,
                hash_password(temp_password),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        conn.commit()
        if cursor.lastrowid is None:
            raise sqlite3.DatabaseError("Impossible de récupérer l'identifiant")
        user_id = cursor.lastrowid
    finally:
        conn.close()

    json_response(
        handler,
        {
            "id": user_id,
            "username": username,
            "temp_password": temp_password,
            "message": (
                "Utilisateur créé. Le mot de passe temporaire ne sera plus affiché."
            ),
        },
        HTTPStatus.CREATED,
    )


def handle_post_api_admin_user_promote(handler: Any, user_id: int) -> None:
    """POST /api/admin/users/{id}/promote : transfère le rôle admin."""
    admin_id = require_admin(handler)
    if admin_id is None:
        return

    conn = _get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        admin = conn.execute(
            "SELECT role, is_active FROM users WHERE id = ?",
            (admin_id,),
        ).fetchone()
        target = conn.execute(
            "SELECT username, role, is_active FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if target is None:
            error_response(handler, "Utilisateur introuvable", HTTPStatus.NOT_FOUND)
            return
        if admin is None or admin["role"] != "admin" or admin["is_active"] != 1:
            error_response(handler, "Admin non actif", HTTPStatus.FORBIDDEN)
            return
        if target["role"] == "admin":
            error_response(
                handler,
                "Cet utilisateur est déjà admin",
                HTTPStatus.BAD_REQUEST,
            )
            return
        if target["is_active"] != 1:
            error_response(
                handler,
                "Un utilisateur désactivé ne peut pas être promu",
                HTTPStatus.BAD_REQUEST,
            )
            return
        if count_active_admins(conn) != 1:
            error_response(
                handler,
                "Le transfert exige exactement un admin actif",
                HTTPStatus.CONFLICT,
            )
            return

        sessions_to_log, documents_to_log = _capture_user_deletion_rows(
            conn,
            admin_id,
        )
        citadelle_memory.set_audit_actor(conn, admin_id)
        try:
            conn.execute(
                "DELETE FROM messages WHERE session_id IN "
                "(SELECT id FROM sessions WHERE user_id = ?)",
                (admin_id,),
            )
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (admin_id,))
        finally:
            citadelle_memory.set_audit_actor(conn, None)
        conn.execute(
            "UPDATE users SET role = 'user' WHERE id = ?",
            (admin_id,),
        )
        conn.execute(
            "UPDATE users SET role = 'admin' WHERE id = ?",
            (user_id,),
        )
        conn.commit()
        username = target["username"]
    finally:
        conn.close()

    _log_deleted_user_rows(sessions_to_log, documents_to_log)
    _revoke_sessions_for_user(admin_id)
    json_response(
        handler,
        {
            "id": user_id,
            "username": username,
            "role": "admin",
            "message": (
                f"Rôle admin transféré à {username}; votre compte devient user."
            ),
        },
    )


def handle_post_api_admin_user_demote(handler: Any, user_id: int) -> None:
    """POST /api/admin/users/{id}/demote."""
    admin_id = require_admin(handler)
    if admin_id is None:
        return

    conn = _get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        user = conn.execute(
            "SELECT username, role, is_active FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if user is None:
            error_response(handler, "Utilisateur introuvable", HTTPStatus.NOT_FOUND)
            return
        if user["role"] != "admin":
            error_response(
                handler,
                "Cet utilisateur n'est pas admin",
                HTTPStatus.BAD_REQUEST,
            )
            return
        if user_id == admin_id:
            error_response(
                handler,
                "Impossible de se rétrograder soi-même",
                HTTPStatus.FORBIDDEN,
            )
            return
        if user["is_active"] == 1 and count_active_admins(conn) <= 1:
            error_response(
                handler,
                "Impossible de rétrograder le dernier admin actif",
                HTTPStatus.FORBIDDEN,
            )
            return

        sessions_to_log, documents_to_log = _capture_user_deletion_rows(
            conn,
            user_id,
        )
        citadelle_memory.set_audit_actor(conn, admin_id)
        try:
            conn.execute(
                "DELETE FROM messages WHERE session_id IN "
                "(SELECT id FROM sessions WHERE user_id = ?)",
                (user_id,),
            )
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        finally:
            citadelle_memory.set_audit_actor(conn, None)
        conn.execute(
            "UPDATE users SET role = 'user' WHERE id = ?",
            (user_id,),
        )
        conn.commit()
        username = user["username"]
    finally:
        conn.close()

    _log_deleted_user_rows(sessions_to_log, documents_to_log)
    _revoke_sessions_for_user(user_id)
    json_response(
        handler,
        {
            "id": user_id,
            "username": username,
            "role": "user",
            "message": "Utilisateur rétrogradé",
        },
    )


def handle_post_api_admin_user_delete(handler: Any, user_id: int) -> None:
    """POST /api/admin/users/{id}/delete : supprime un compte."""
    admin_id = require_admin(handler)
    if admin_id is None:
        return

    conn = _get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        user = conn.execute(
            "SELECT username, role, is_active FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if user is None:
            error_response(handler, "Utilisateur introuvable", HTTPStatus.NOT_FOUND)
            return
        if user_id == admin_id:
            error_response(
                handler,
                "Impossible de se supprimer soi-même",
                HTTPStatus.FORBIDDEN,
            )
            return
        if (
            user["role"] == "admin"
            and user["is_active"] == 1
            and count_active_admins(conn) <= 1
        ):
            error_response(
                handler,
                "Impossible de supprimer le dernier admin actif",
                HTTPStatus.FORBIDDEN,
            )
            return

        username = user["username"]
        sessions_to_log, documents_to_log = _capture_user_deletion_rows(
            conn,
            user_id,
        )
        citadelle_memory.set_audit_actor(conn, admin_id)
        try:
            conn.execute(
                "DELETE FROM messages WHERE session_id IN "
                "(SELECT id FROM sessions WHERE user_id = ?)",
                (user_id,),
            )
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
        finally:
            citadelle_memory.set_audit_actor(conn, None)
        conn.commit()
    finally:
        conn.close()

    _log_deleted_user_rows(sessions_to_log, documents_to_log)
    _revoke_sessions_for_user(user_id)
    json_response(
        handler,
        {"id": user_id, "username": username, "deleted": True},
    )


def handle_post_api_admin_user_reset_password(handler: Any, user_id: int) -> None:
    """POST /api/admin/users/{id}/reset-password."""
    if require_admin(handler) is None:
        return

    conn = _get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        user = conn.execute(
            "SELECT username FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if user is None:
            error_response(handler, "Utilisateur introuvable", HTTPStatus.NOT_FOUND)
            return

        temp_password = generate_strong_password()
        conn.execute(
            "UPDATE users SET password_hash = ?, must_change_password = 1 "
            "WHERE id = ?",
            (hash_password(temp_password), user_id),
        )
        conn.commit()
        username = user["username"]
    finally:
        conn.close()

    _revoke_sessions_for_user(user_id)
    json_response(
        handler,
        {
            "id": user_id,
            "username": username,
            "temp_password": temp_password,
            "message": (
                "Mot de passe réinitialisé. L'utilisateur devra le changer "
                "à sa prochaine connexion."
            ),
        },
    )


def handle_post_api_admin_user_deactivate(handler: Any, user_id: int) -> None:
    """POST /api/admin/users/{id}/deactivate."""
    admin_id = require_admin(handler)
    if admin_id is None:
        return

    conn = _get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        user = conn.execute(
            "SELECT role, is_active FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if user is None:
            error_response(handler, "Utilisateur introuvable", HTTPStatus.NOT_FOUND)
            return
        if user_id == admin_id:
            error_response(
                handler,
                "Auto-désactivation interdite",
                HTTPStatus.FORBIDDEN,
            )
            return
        if user["role"] == "admin" and user["is_active"] == 1:
            active_admins = conn.execute(
                "SELECT COUNT(*) FROM users "
                "WHERE role = 'admin' AND is_active = 1"
            ).fetchone()[0]
            if active_admins <= 1:
                error_response(
                    handler,
                    "Impossible de désactiver le dernier admin actif",
                    HTTPStatus.FORBIDDEN,
                )
                return

        sessions_to_log, documents_to_log = _capture_user_deletion_rows(
            conn,
            user_id,
        )
        citadelle_memory.set_audit_actor(conn, admin_id)
        try:
            conn.execute(
                "DELETE FROM messages WHERE session_id IN "
                "(SELECT id FROM sessions WHERE user_id = ?)",
                (user_id,),
            )
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        finally:
            citadelle_memory.set_audit_actor(conn, None)
        conn.execute(
            "UPDATE users SET is_active = 0 WHERE id = ?",
            (user_id,),
        )
        conn.commit()
    finally:
        conn.close()

    _log_deleted_user_rows(sessions_to_log, documents_to_log)
    _revoke_sessions_for_user(user_id)
    json_response(handler, {"message": "Utilisateur désactivé"})


def handle_post_api_admin_user_activate(handler: Any, user_id: int) -> None:
    """POST /api/admin/users/{id}/activate."""
    if require_admin(handler) is None:
        return

    conn = _get_db_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        user = conn.execute(
            "SELECT id FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if user is None:
            error_response(handler, "Utilisateur introuvable", HTTPStatus.NOT_FOUND)
            return
        conn.execute(
            "UPDATE users SET is_active = 1 WHERE id = ?",
            (user_id,),
        )
        conn.commit()
    finally:
        conn.close()

    json_response(handler, {"message": "Utilisateur réactivé"})

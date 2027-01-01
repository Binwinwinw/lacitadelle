#!/usr/bin/env python3
"""login_server : proxy Python local pour le login multi-utilisateurs V2.

Sert les pages de login et de chat, gère les cookies de session,
filtre les conversations par user_id, et proxy les requêtes de chat
vers llamafile (localhost:8080).

Voir dev/docs/LOGIN_CONTRACT.md pour l'architecture complète.

Usage :
    python dev/tools/login_server.py

Port par défaut : 8081 (loopback uniquement).

Aucune dépendance externe. Python 3.10+ requis.
"""

from __future__ import annotations

import json
import logging
import os
import re
import secrets
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import citadelle_memory
from citadelle_memory import (
    DB_PATH as MEMORY_DB_PATH,
    add_conversation_document,
    add_message,
    create_session_for_user,
    delete_conversation_document_for_user,
    ensure_admin_exists,
    generate_strong_password,
    get_conversation_document_for_user,
    get_messages_for_user,
    get_preferences,
    get_session_for_user,
    get_setting,
    hash_password,
    list_sessions_for_user,
    migrate_to_v3,
    migrate_to_v4,
    migrate_to_v5,
    migrate_to_v6,
    migrate_to_v8,
    migrate_to_v9,
    migrate_to_v10,
    migrate_to_v11,
    migrate_to_v13,
    migrate_to_v14,
    migrate_to_v15,
    record_inference,
    set_preferences,
    set_setting,
    verify_password,
)
from diagnostic import (
    get_gpu_status,
    get_llama_gpu_layers,
    get_recent_logs,
    get_runtime_status,
)
from model_health import DEFAULT_MODEL_PATH
from nodes.extract_text import (
    CHAT_DOCUMENT_EXTENSIONS,
    MAX_MARKDOWN_BYTES,
    DocumentLimitError,
    ExtractTextError,
    extract_markdown_document,
)
from nodes.index_fts5 import index_fts5, search_fts5
from paths import get_bundle_dir
from tokenizer import count_tokens
from workflow_runner import (
    UnknownWorkflowError,
    WorkflowPathError,
    run_workflow_by_name,
)

import admin
import auth
import chat
import security
import settings
import static

PROXY_HOST = "127.0.0.1"
PROXY_PORT = 8081
LLAMAFILE_URL = settings.LLAMAFILE_URL
LLAMAFILE_MODELS_URL = settings.LLAMAFILE_MODELS_URL
LLAMAFILE_PROXY_TIMEOUT = settings.LLAMAFILE_PROXY_TIMEOUT
TOOLS_BUNDLE_DIR = get_bundle_dir() / "dev" / "tools"
from settings import (
    _get_allowed_models,
    DEFAULT_CHAT_MODEL_PROFILE,
    extract_model_name,
    get_recommended_model,
    get_setting,
    load_system_prompt,
    PROMPT_FILE,
    set_setting,
)

WEB_DIR = static.WEB_DIR
PROMPT_FILE = settings.PROMPT_FILE
MODEL_PROFILE_CONFIG_PATH = settings.MODEL_PROFILE_CONFIG_PATH
ORNITH_MODEL_FILENAME = settings.ORNITH_MODEL_FILENAME
MAX_CONTEXT_TOKENS = settings.MAX_CONTEXT_TOKENS
DEFAULT_CHAT_RESPONSE_TOKENS = settings.DEFAULT_CHAT_RESPONSE_TOKENS
DEFAULT_MODEL_PATH = settings.DEFAULT_MODEL_PATH
LOCAL_PROFILE_CONFIG_WARNINGS: set[tuple[str, str]] = set()

SESSION_COOKIE_NAME = auth.SESSION_COOKIE_NAME
SESSION_TTL_SECONDS = auth.SESSION_TTL_SECONDS
HTTP_TIMEOUT = auth.HTTP_TIMEOUT
SQLITE_TIMEOUT = auth.SQLITE_TIMEOUT
MAX_POST_BODY_SIZE = 1_048_576
MAX_CHAT_UPLOAD_BODY_SIZE = MAX_MARKDOWN_BYTES + 16_384
CHAT_UPLOAD_PLATFORM = chat.CHAT_UPLOAD_PLATFORM
POSIX_CHAT_TEXT_UPLOADS_ENABLED = chat.POSIX_CHAT_TEXT_UPLOADS_ENABLED
MAX_DOCUMENT_CONTEXT_TOKENS = 4000
MAX_DOCUMENT_CONTEXT_CHARS = MAX_DOCUMENT_CONTEXT_TOKENS * 4
MAX_DOCUMENT_PASSAGES = 12
CHAT_RESPONSE_TRUNCATION_MARKER = "\n\n[Tronqué]"
CHAT_RESPONSE_INTERRUPTED_MARKER = "\n\n[Interrompu]"
CHAT_RESPONSE_BUDGET_EXHAUSTED_MESSAGE = "Budget de contexte épuisé"
CSRF_TOKEN_HEADER = security.CSRF_TOKEN_HEADER
CSRF_EXEMPT_PATHS = security.CSRF_EXEMPT_PATHS
SESSION_MSG_RE = security.SESSION_MSG_RE
CHAT_DOCUMENT_RE = security.CHAT_DOCUMENT_RE
ADMIN_USER_ACTION_RE = security.ADMIN_USER_ACTION_RE
USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_-]{3,50}$")
ADMIN_USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_]{3,30}$")
INVALID_GGUF_MESSAGE = (
    "Le fichier GGUF est invalide (inexistant, vide ou mauvaise extension)"
)
MODEL_NOT_ALLOWED_MESSAGE = (
    "Ce modèle n'est pas autorisé. Ajoutez-le dans "
    '"Modèles autorisés" avant de le sélectionner'
)
EXEMPT_PATHS_WHEN_MUST_CHANGE = auth.EXEMPT_PATHS_WHEN_MUST_CHANGE

SESSIONS = auth.SESSIONS
MUST_CHANGE = auth.MUST_CHANGE
SESSION_EXPIRY = auth.SESSION_EXPIRY
CSRF_TOKENS = auth.CSRF_TOKENS

from auth import (
    _get_db_connection,
    check_must_change_gate,
    create_session_token,
    csrf_token_for_session,
    error_response,
    get_authenticated_user_id,
    get_user_from_token,
    handle_post_change_password,
    handle_post_login,
    handle_post_logout,
    handle_post_register,
    read_cookie_token,
    redirect,
    revoke_session,
    set_cookie_token,
    clear_cookie_token,
)
from security import (
    csrf_token_is_valid,
    rate_limit_remaining,
    rate_limit_response,
)
from static import (
    handle_get_admin,
    handle_get_api_me,
    handle_get_api_sessions,
    handle_get_change_password,
    handle_get_diagnostic,
    handle_get_index,
    handle_get_login,
    handle_get_register,
    handle_get_settings,
    handle_post_api_sessions,
    serve_static,
)
from settings import (
    handle_get_preferences,
    handle_post_settings_preferences,
    handle_post_settings_web_search,
)
from admin import (
    count_active_admins,
    handle_get_api_admin_users,
    handle_get_api_diagnostic,
    handle_get_api_diagnostic_logs,
    handle_get_api_indicators,
    handle_get_api_logs_tail,
    handle_get_api_settings_allowed_models,
    handle_get_api_settings_model,
    handle_post_api_admin_model_use,
    handle_post_api_admin_user_activate,
    handle_post_api_admin_user_deactivate,
    handle_post_api_admin_user_delete,
    handle_post_api_admin_user_demote,
    handle_post_api_admin_user_promote,
    handle_post_api_admin_user_reset_password,
    handle_post_api_admin_users_create,
    handle_post_api_settings_allowed_models,
    handle_post_api_workflow_run,
)
from nodes.extract_text import MAX_MARKDOWN_BYTES

from chat import (
    _build_document_context,
    _get_document_chat_history_budget,
    _send_sse_event,
    call_llamafile,
    get_chat_upload_capabilities,
    handle_delete_chat_document,
    handle_get_chat_upload_capabilities,
    handle_get_messages,
    handle_post_chat_upload,
    handle_post_message,
    has_suspected_loop,
    proxy_llamafile,
)
from tempfile import TemporaryDirectory
from datetime import datetime

from auth import (
    LoginError,
    is_session_valid,
)
from model_health import CURRENT_MODEL_FILE
from settings import (
    _get_chat_model_profile,
    _load_model_profile_config,
    _local_model_profile_config_path,
)

__all__ = [
    "RequestHandler",
    "main",
    "SESSIONS",
    "MUST_CHANGE",
    "SESSION_EXPIRY",
    "CSRF_TOKENS",
    "LoginError",
    "is_session_valid",
    "extract_model_name",
    "_get_chat_model_profile",
    "_load_model_profile_config",
    "_local_model_profile_config_path",
    "load_system_prompt",
    "datetime",
    "_get_allowed_models",
    "CURRENT_MODEL_FILE",
    "_send_sse_event",
    "has_suspected_loop",
]



class RequestHandler(BaseHTTPRequestHandler):
    """Gère l'authentification, le chat et l'administration en lecture seule."""

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        retry_after = rate_limit_remaining(self, path, "GET")
        if retry_after is not None:
            rate_limit_response(self, retry_after)
            return
        if check_must_change_gate(self, read_cookie_token(self), path):
            return
        try:
            if path == "/login":
                handle_get_login(self)
            elif path == "/register":
                handle_get_register(self)
            elif path == "/change-password":
                handle_get_change_password(self)
            elif path == "/settings":
                handle_get_settings(self)
            elif path == "/admin":
                handle_get_admin(self)
            elif path == "/diagnostic":
                handle_get_diagnostic(self)
            elif path == "/":
                handle_get_index(self)
            elif path == "/login.html":
                serve_static(self, "login.html")
            elif path == "/register.html":
                serve_static(self, "register.html")
            elif path == "/change-password.html":
                serve_static(self, "change-password.html")
            elif path == "/style.css":
                serve_static(self, "style.css")
            elif path == "/chat.js":
                serve_static(self, "chat.js")
            elif path == "/vendor/marked.umd.js":
                serve_static(self, "vendor/marked.umd.js")
            elif path == "/vendor/purify.min.js":
                serve_static(self, "vendor/purify.min.js")
            elif path == "/api/sessions":
                handle_get_api_sessions(self)
            elif path == "/api/preferences":
                handle_get_preferences(self)
            elif path == "/api/me":
                handle_get_api_me(self)
            elif path == "/api/chat/upload/capabilities":
                handle_get_chat_upload_capabilities(self)
            elif path == "/api/llamafile/v1/models":
                proxy_llamafile(self, LLAMAFILE_MODELS_URL, "GET")
            elif path == "/api/settings/model":
                handle_get_api_settings_model(self)
            elif path == "/api/settings/allowed_models":
                handle_get_api_settings_allowed_models(self)
            elif path == "/api/admin/users":
                handle_get_api_admin_users(self)
            elif path == "/api/logs/tail":
                handle_get_api_logs_tail(self)
            elif path == "/api/indicators":
                handle_get_api_indicators(self)
            elif path == "/api/diagnostic":
                handle_get_api_diagnostic(self)
            elif path == "/api/diagnostic/logs":
                handle_get_api_diagnostic_logs(self)
            else:
                match = SESSION_MSG_RE.match(path)
                if match:
                    handle_get_messages(self, int(match.group(1)))
                else:
                    self.send_error(HTTPStatus.NOT_FOUND)
        except NotImplementedError:
            self.send_error(HTTPStatus.NOT_IMPLEMENTED)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        is_chat_upload = path == "/api/chat/upload"
        chat_upload_prechecked = False
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except (TypeError, ValueError):
            error_response(self, "Requête invalide", HTTPStatus.BAD_REQUEST)
            self.close_connection = True
            return
        if content_length < 0:
            error_response(self, "Requête invalide", HTTPStatus.BAD_REQUEST)
            self.close_connection = True
            return
        if is_chat_upload and content_length > MAX_CHAT_UPLOAD_BODY_SIZE:
            error_response(
                self,
                "Requête de téléversement trop volumineuse",
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
            )
            self.close_connection = True
            return
        if content_length > MAX_POST_BODY_SIZE:
            error_response(
                self,
                "Requête trop volumineuse",
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
            )
            self.close_connection = True
            return
        if is_chat_upload:
            if get_authenticated_user_id(self) is None:
                error_response(self, "Non authentifié", HTTPStatus.UNAUTHORIZED)
                self.close_connection = True
                return
            if check_must_change_gate(self, read_cookie_token(self), path):
                return
            if not csrf_token_is_valid(self):
                error_response(self, "CSRF token invalid", HTTPStatus.FORBIDDEN)
                self.close_connection = True
                return
            retry_after = rate_limit_remaining(self, path, "POST")
            if retry_after is not None:
                rate_limit_response(self, retry_after)
                return
            chat_upload_prechecked = True
        self._post_body = self.rfile.read(content_length)
        if len(self._post_body) != content_length:
            error_response(self, "Requête incomplète", HTTPStatus.BAD_REQUEST)
            self.close_connection = True
            return
        is_chat_path = (
            SESSION_MSG_RE.fullmatch(path) is not None
            or is_chat_upload
            or path == "/api/llamafile/v1/chat/completions"
        )
        if not is_chat_path:
            retry_after = rate_limit_remaining(self, path, "POST")
            if retry_after is not None:
                rate_limit_response(self, retry_after)
                return
        if (
            not chat_upload_prechecked
            and check_must_change_gate(self, read_cookie_token(self), path)
        ):
            return
        if (
            not chat_upload_prechecked
            and path not in CSRF_EXEMPT_PATHS
            and get_authenticated_user_id(self) is not None
            and not csrf_token_is_valid(self)
        ):
            error_response(
                self,
                "CSRF token invalid",
                HTTPStatus.FORBIDDEN,
            )
            return
        try:
            if path == "/login":
                handle_post_login(self)
            elif path == "/register":
                handle_post_register(self)
            elif path == "/change-password":
                handle_post_change_password(self)
            elif path == "/settings/preferences":
                handle_post_settings_preferences(self)
            elif path == "/settings/web-search":
                handle_post_settings_web_search(self)
            elif path == "/api/admin/users":
                handle_post_api_admin_users_create(self)
            elif path == "/api/admin/model/use":
                handle_post_api_admin_model_use(self)
            elif path == "/api/workflow/run":
                handle_post_api_workflow_run(self)
            elif path == "/api/chat/upload":
                handle_post_chat_upload(self)
            elif path == "/api/settings/allowed_models":
                handle_post_api_settings_allowed_models(self)
            elif path == "/api/llamafile/v1/chat/completions":
                proxy_llamafile(self, LLAMAFILE_URL, "POST")
            elif path == "/logout":
                handle_post_logout(self)
            elif path == "/api/sessions":
                handle_post_api_sessions(self)
            else:
                admin_user_action = ADMIN_USER_ACTION_RE.fullmatch(path)
                if admin_user_action:
                    user_id = int(admin_user_action.group(1))
                    action = admin_user_action.group(2)
                    if action == "deactivate":
                        handle_post_api_admin_user_deactivate(self, user_id)
                    elif action == "activate":
                        handle_post_api_admin_user_activate(self, user_id)
                    elif action == "promote":
                        handle_post_api_admin_user_promote(self, user_id)
                    elif action == "demote":
                        handle_post_api_admin_user_demote(self, user_id)
                    elif action == "reset-password":
                        handle_post_api_admin_user_reset_password(self, user_id)
                    else:
                        handle_post_api_admin_user_delete(self, user_id)
                else:
                    match = SESSION_MSG_RE.match(path)
                    if match:
                        handle_post_message(self, int(match.group(1)))
                    else:
                        self.send_error(HTTPStatus.NOT_FOUND)
        except NotImplementedError:
            self.send_error(HTTPStatus.NOT_IMPLEMENTED)
        except OSError:
            pass

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        match = CHAT_DOCUMENT_RE.fullmatch(path)
        if match is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        if get_authenticated_user_id(self) is None:
            error_response(self, "Non authentifié", HTTPStatus.UNAUTHORIZED)
            return
        if check_must_change_gate(self, read_cookie_token(self), path):
            return
        if not csrf_token_is_valid(self):
            error_response(self, "CSRF token invalid", HTTPStatus.FORBIDDEN)
            return
        handle_delete_chat_document(self, int(match.group(1)))

    def log_message(self, format: str, *args: Any) -> None:
        """Écrit le journal HTTP avec un préfixe propre au proxy."""
        sys.stderr.write(f"[proxy] {self.address_string()} - {format % args}\n")


def main() -> int:
    """Migre la base V3 puis démarre le serveur local."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    if sys.platform == "win32":
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    SESSIONS.clear()
    MUST_CHANGE.clear()
    SESSION_EXPIRY.clear()
    CSRF_TOKENS.clear()
    try:
        migrate_to_v3()
        migrate_to_v4()
        migrate_to_v5()
        migrate_to_v6()
        migrate_to_v8()
        migrate_to_v9()
        migrate_to_v10()
        migrate_to_v11()
        migrate_to_v13()
        migrate_to_v14()
        migrate_to_v15()
        created, _, password, message = ensure_admin_exists()
    except (OSError, sqlite3.Error, ValueError, MemoryError) as exc:
        print(
            f"[ADMIN] ERREUR lors de la migration/vérification/création : {exc}",
            file=sys.stderr,
        )
        print(
            "[ADMIN] Action manuelle : python dev/tools/create_admin.py "
            "--username superadmin",
            file=sys.stderr,
        )
        sys.exit(1)
    else:
        print(f"[ADMIN] {message}")
        if created and password is not None:
            print(f"[ADMIN] Mot de passe superadmin : {password}")
            print(
                "[ADMIN] Notez ce mot de passe; il ne sera plus affiché."
            )

    server = HTTPServer((PROXY_HOST, PROXY_PORT), RequestHandler)
    print(f"Proxy La Citadelle démarré sur http://{PROXY_HOST}:{PROXY_PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

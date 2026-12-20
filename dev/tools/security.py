#!/usr/bin/env python3
"""security : rate limiting, CSRF et détection HTTPS pour La Citadelle.

Extrait de login_server.py. Aucun import circulaire : stdlib uniquement.
"""

from __future__ import annotations

import hmac
import ipaddress
import json
import math
import re
import ssl
import time
from collections import deque
from http import HTTPStatus
from typing import Any
from urllib.parse import parse_qs, urlparse

CSRF_TOKEN_HEADER = "X-CSRF-Token"
CSRF_EXEMPT_PATHS = {"/login", "/register"}

SESSION_MSG_RE = re.compile(r"^/api/sessions/(\d+)/messages$")
CHAT_DOCUMENT_RE = re.compile(r"^/api/chat/document/(\d+)$")
ADMIN_USER_ACTION_RE = re.compile(
    r"^/api/admin/users/(\d+)/(deactivate|activate|promote|demote|delete|reset-password)$"
)


def _client_ip(handler: Any) -> str:
    remote = handler.client_address[0]
    try:
        remote_ip = ipaddress.ip_address(remote)
    except (TypeError, ValueError):
        return str(remote)
    if remote_ip.is_loopback:
        forwarded_for = handler.headers.get("X-Forwarded-For", "")
        for value in forwarded_for.split(","):
            try:
                return str(ipaddress.ip_address(value.strip()))
            except ValueError:
                continue
    return str(remote_ip)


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


def _rate_limit_policy(
    path: str,
    method: str,
) -> tuple[str, int, int] | None:
    if path.startswith("/api/admin/") or path in {
        "/api/settings/model",
        "/api/settings/allowed_models",
    }:
        return "admin", 10, 60
    if method == "POST" and (
        SESSION_MSG_RE.fullmatch(path) is not None
        or path in {
            "/api/chat/upload",
            "/api/llamafile/v1/chat/completions",
        }
    ):
        return "chat", 30, 60
    return None


def _rate_limit_state(handler: Any, now: float) -> dict:
    state = getattr(handler.server, "_citadelle_rate_limits", None)
    if not isinstance(state, dict):
        state = {
            "windows": {},
            "login_blocks": {},
            "last_cleanup": now,
        }
        handler.server._citadelle_rate_limits = state

    if now - state["last_cleanup"] >= 3600:
        cutoff = now - 3600
        for key, timestamps in list(state["windows"].items()):
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()
            if not timestamps:
                del state["windows"][key]
        for ip, blocked_until in list(state["login_blocks"].items()):
            if blocked_until <= now:
                del state["login_blocks"][ip]
        state["last_cleanup"] = now
    return state


def rate_limit_remaining(
    handler: Any,
    path: str,
    method: str,
) -> int | None:
    policy = _rate_limit_policy(path, method)
    if policy is None:
        return None

    category, limit, window_seconds = policy
    now = time.monotonic()
    state = _rate_limit_state(handler, now)
    ip = _client_ip(handler)
    key = (category, ip)
    timestamps = state["windows"].setdefault(key, deque())
    cutoff = now - window_seconds
    while timestamps and timestamps[0] <= cutoff:
        timestamps.popleft()
    if len(timestamps) >= limit:
        return max(1, math.ceil(window_seconds - (now - timestamps[0])))

    timestamps.append(now)
    return None


def login_rate_limit_remaining(handler: Any) -> int | None:
    now = time.monotonic()
    state = _rate_limit_state(handler, now)
    ip = _client_ip(handler)
    blocked_until = state["login_blocks"].get(ip, 0)
    if blocked_until > now:
        return math.ceil(blocked_until - now)
    state["login_blocks"].pop(ip, None)

    key = ("login", ip)
    failures = state["windows"].setdefault(key, deque())
    cutoff = now - 300
    while failures and failures[0] <= cutoff:
        failures.popleft()
    if len(failures) >= 5:
        state["login_blocks"][ip] = now + 900
        del state["windows"][key]
        return 900
    return None


def record_login_failure(handler: Any) -> None:
    now = time.monotonic()
    state = _rate_limit_state(handler, now)
    ip = _client_ip(handler)
    key = ("login", ip)
    failures = state["windows"].setdefault(key, deque())
    cutoff = now - 300
    while failures and failures[0] <= cutoff:
        failures.popleft()
    failures.append(now)


def clear_login_failures(handler: Any) -> None:
    state = _rate_limit_state(handler, time.monotonic())
    state["windows"].pop(("login", _client_ip(handler)), None)


def rate_limit_response(
    handler: Any,
    retry_after: int,
) -> None:
    body = json.dumps({"error": "Too Many Requests"}).encode("utf-8")
    handler.send_response(HTTPStatus.TOO_MANY_REQUESTS)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Retry-After", str(retry_after))
    handler.end_headers()
    handler.wfile.write(body)


def csrf_token_from_request(handler: Any) -> str | None:
    token = handler.headers.get(CSRF_TOKEN_HEADER)
    if token:
        return token
    if handler.headers.get_content_type() != "application/x-www-form-urlencoded":
        return None
    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        return None
    fields = parse_qs(
        _read_post_body(handler, content_length).decode("utf-8", errors="replace"),
        keep_blank_values=True,
    )
    return fields.get("csrf_token", [None])[0]


def _read_post_body(handler: Any, content_length: int) -> bytes:
    """Lit le corps POST, en réutilisant le buffer déjà lu par le handler."""
    body = getattr(handler, "_post_body", None)
    if isinstance(body, bytes):
        return body
    return handler.rfile.read(content_length)


def csrf_token_is_valid(handler: Any) -> bool:
    from auth import csrf_token_for_session, read_cookie_token

    expected = csrf_token_for_session(read_cookie_token(handler))
    provided = csrf_token_from_request(handler)
    return (
        expected is not None
        and provided is not None
        and hmac.compare_digest(expected, provided)
    )

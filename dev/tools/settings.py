#!/usr/bin/env python3
"""settings : configuration modèle, profils et préférences pour La Citadelle.

Extrait de login_server.py. Dépend de citadelle_memory et paths uniquement.
"""

from __future__ import annotations

import json
import os
import platform
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path, PureWindowsPath
from typing import Any

import citadelle_memory
from citadelle_memory import (
    DB_PATH as MEMORY_DB_PATH,
)
from citadelle_memory import (
    get_setting,
    set_preferences,
    set_setting,
)
from paths import get_bundle_dir

MODEL_PROFILE_CONFIG_PATH = get_bundle_dir() / "dev" / "tools" / "llamafile_config.json"
PROMPT_FILE = Path(__file__).resolve().parent.joinpath("prompts", "system.txt")
ORNITH_MODEL_FILENAME = "Ornith-1.5-9B-Q4_K_M.gguf"


def detect_gpu_available() -> bool:
    """Détecte si un GPU NVIDIA est disponible via nvidia-smi."""
    try:
        result = subprocess.run(
            ["nvidia-smi"],
            capture_output=True,
            timeout=5,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return False


def detect_ram_gb() -> float:
    """Détecte la RAM totale en Go."""
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    kb = int(line.split()[1])
                    return kb / (1024 * 1024)
    except (FileNotFoundError, ValueError, IndexError):
        pass
    return 0.0


DEFAULT_MODEL_QWEN_4B = str(
    get_bundle_dir() / "dev" / "tools" / "vendor" / "llamafile" / "Qwen3-4B-Q4_K_M.gguf"
)
DEFAULT_MODEL_QWEN_2B = str(
    get_bundle_dir()
    / "dev"
    / "tools"
    / "vendor"
    / "llamafile"
    / "Qwen3.5-2B-Q4_K_M.gguf"
)


def get_default_model_for_env() -> str:
    """Retourne le chemin du modèle par défaut (Qwen3.5-2B pour compatibilité maximale)."""
    return DEFAULT_MODEL_QWEN_2B


MAX_CONTEXT_TOKENS = 8000  # 1 token ≈ 4 caractères
DEFAULT_CHAT_RESPONSE_TOKENS = 2_048
DEFAULT_MODEL_PATH = str(
    get_bundle_dir()
    / "dev"
    / "tools"
    / "vendor"
    / "llamafile"
    / "Qwen3.5-2B-Q4_K_M.gguf"
)
LLAMAFILE_URL = "http://127.0.0.1:8080/v1/chat/completions"
LLAMAFILE_MODELS_URL = "http://127.0.0.1:8080/v1/models"
LLAMAFILE_PROXY_TIMEOUT = 60


def _normalized_model_path(model_path: str) -> str:
    return os.path.normcase(os.path.normpath(model_path))


def _get_allowed_models() -> list[str]:
    raw_models = get_setting("allowed_models", db_path=citadelle_memory.DB_PATH)
    if raw_models is None:
        return []
    models = json.loads(raw_models)
    if not isinstance(models, list) or any(
        not isinstance(model_path, str) for model_path in models
    ):
        raise ValueError("allowed_models must be a JSON array of strings")
    if platform.system() != "Windows":
        return [
            model_path for model_path in models if not PureWindowsPath(model_path).drive
        ]
    return models


def get_recommended_model() -> str | None:
    """Retourne Ornith s'il est présent et explicitement whitelisté."""
    for model_path in _get_allowed_models():
        path = Path(model_path).expanduser()
        if not path.is_absolute():
            path = get_bundle_dir() / path
        if path.name.casefold() == ORNITH_MODEL_FILENAME.casefold() and path.is_file():
            return str(path.resolve())
    return None


LOCAL_PROFILE_CONFIG_WARNINGS: set[tuple[str, str]] = set()


class ChatModelProfile:
    __slots__ = ("context_budget_tokens", "max_response_tokens", "thinking_toggle")

    def __init__(
        self,
        context_budget_tokens: int = MAX_CONTEXT_TOKENS,
        max_response_tokens: int = DEFAULT_CHAT_RESPONSE_TOKENS,
        thinking_toggle: bool = False,
    ) -> None:
        self.context_budget_tokens = context_budget_tokens
        self.max_response_tokens = max_response_tokens
        self.thinking_toggle = thinking_toggle


DEFAULT_CHAT_MODEL_PROFILE = ChatModelProfile()

FALLBACK_SYSTEM_PROMPT = (
    "Tu es Nexxus, l'assistant IA de La Citadelle. "
    "Réponds en français de façon claire et concise. "
    "Le modèle actif est {model_name}. Date : {date}. "
    "Utilisateur : {username}. Session : {session_id}."
)


def _get_db_connection() -> sqlite3.Connection:
    """Ouvre une connexion SQLite à memory.db (configurable pour tests)."""
    path = citadelle_memory.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def extract_model_name() -> str:
    """Retourne le modèle actif, ou la recommandation locale/fallback."""
    try:
        current_model = get_setting(
            "current_model_path",
            db_path=citadelle_memory.DB_PATH,
        )
    except sqlite3.OperationalError as exc:
        if "no such table: settings" not in str(exc).lower():
            raise
        current_model = None
    if isinstance(current_model, str) and current_model.strip():
        return Path(current_model).name
    try:
        recommended_model = get_recommended_model()
    except sqlite3.OperationalError as exc:
        if "no such table: settings" not in str(exc).lower():
            raise
        recommended_model = None
    return Path(recommended_model or get_default_model_for_env()).name


WEB_SEARCH_SETTING_KEY = "web_search_enabled"


def get_web_search_enabled() -> bool:
    """Retourne si la recherche Web est activée (désactivée par défaut)."""
    value = get_setting(WEB_SEARCH_SETTING_KEY, db_path=citadelle_memory.DB_PATH)
    return value == "1"


def _local_model_profile_config_path() -> Path:
    return citadelle_memory.CITADELLE_DATA_DIR / "llamafile_config.local.json"


def _warn_local_profile_config(path: Path, cause: str) -> None:
    warning_key = (str(path), cause)
    if warning_key in LOCAL_PROFILE_CONFIG_WARNINGS:
        return
    LOCAL_PROFILE_CONFIG_WARNINGS.add(warning_key)
    sys.stderr.write(
        "[config] Surcharge locale des profils ignorée "
        f"({cause}); configuration versionnée conservée.\n"
    )


def _valid_local_profile_value(key: str, value: Any) -> bool:
    if key in {"context_budget_tokens", "max_response_tokens"}:
        return isinstance(value, int) and not isinstance(value, bool) and value > 0
    if key == "thinking_toggle":
        return isinstance(value, bool)
    return False


def _load_model_profile_config() -> dict:
    try:
        with MODEL_PROFILE_CONFIG_PATH.open("r", encoding="utf-8") as config_file:
            config = json.load(config_file)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(
            "Impossible de lire la configuration des profils modèle"
        ) from exc
    if not isinstance(config, dict):
        raise ValueError("La configuration des profils modèle doit être un objet")

    profiles = config.get("model_profiles", {})
    if not isinstance(profiles, dict):
        raise ValueError("model_profiles doit être un objet")

    local_path = _local_model_profile_config_path()
    try:
        with local_path.open("r", encoding="utf-8") as local_file:
            local_config = json.load(local_file)
    except FileNotFoundError:
        return config
    except (OSError, UnicodeError, json.JSONDecodeError):
        _warn_local_profile_config(local_path, "fichier illisible ou JSON invalide")
        return config

    if not isinstance(local_config, dict):
        _warn_local_profile_config(local_path, "la racine doit être un objet")
        return config

    if "assets" in local_config:
        _warn_local_profile_config(local_path, "la clé assets n'est pas surchargeable")
    for key in local_config.keys() - {"model_profiles", "assets"}:
        _warn_local_profile_config(local_path, f"clé racine inconnue: {key}")

    local_profiles = local_config.get("model_profiles", {})
    if not isinstance(local_profiles, dict):
        _warn_local_profile_config(
            local_path,
            "model_profiles doit être un objet",
        )
        return config

    merged_profiles = dict(profiles)
    valid_profile_keys = {
        "context_budget_tokens",
        "max_response_tokens",
        "thinking_toggle",
    }
    for model_name, local_profile in local_profiles.items():
        if not isinstance(local_profile, dict):
            _warn_local_profile_config(
                local_path,
                f"profil invalide: {model_name}",
            )
            continue

        valid_values = {}
        for key, value in local_profile.items():
            if key not in valid_profile_keys:
                _warn_local_profile_config(
                    local_path,
                    f"clé de profil inconnue: {model_name}.{key}",
                )
            elif _valid_local_profile_value(key, value):
                valid_values[key] = value
            else:
                _warn_local_profile_config(
                    local_path,
                    f"valeur invalide: {model_name}.{key}",
                )

        if model_name not in profiles:
            if valid_profile_keys.issubset(valid_values):
                merged_profiles[model_name] = valid_values
            else:
                _warn_local_profile_config(
                    local_path,
                    f"profil inconnu incomplet: {model_name}",
                )
            continue

        default_profile = profiles[model_name]
        if not isinstance(default_profile, dict):
            continue
        merged_profile = dict(default_profile)
        merged_profile.update(valid_values)
        merged_profiles[model_name] = merged_profile

    merged_config = dict(config)
    merged_config["model_profiles"] = merged_profiles
    return merged_config


def _get_chat_model_profile(model_name: str) -> ChatModelProfile:
    config = _load_model_profile_config()
    profiles = config.get("model_profiles", {})
    profile_data = profiles.get(model_name)
    if profile_data is None:
        return DEFAULT_CHAT_MODEL_PROFILE
    if not isinstance(profile_data, dict):
        raise ValueError(f"Le profil du modèle {model_name} doit être un objet")

    context_budget = profile_data.get("context_budget_tokens")
    max_response = profile_data.get("max_response_tokens")
    thinking_toggle = profile_data.get("thinking_toggle")
    if (
        not isinstance(context_budget, int)
        or isinstance(context_budget, bool)
        or context_budget <= 0
    ):
        raise ValueError(f"context_budget_tokens invalide pour le modèle {model_name}")
    if (
        not isinstance(max_response, int)
        or isinstance(max_response, bool)
        or max_response <= 0
    ):
        raise ValueError(f"max_response_tokens invalide pour le modèle {model_name}")
    if not isinstance(thinking_toggle, bool):
        raise ValueError(f"thinking_toggle invalide pour le modèle {model_name}")

    return ChatModelProfile(
        context_budget_tokens=context_budget,
        max_response_tokens=max_response,
        thinking_toggle=thinking_toggle,
    )


def load_system_prompt(
    model_name: str,
    username: str,
    session_id: int | str,
) -> str:
    """Charge le prompt Nexxus et injecte le contexte de cette requête."""
    try:
        template = (
            Path(__file__)
            .resolve()
            .parent.joinpath("prompts", "system.txt")
            .read_text(encoding="utf-8")
        )
    except FileNotFoundError:
        template = FALLBACK_SYSTEM_PROMPT
    return template.format(
        date=datetime.now().strftime("%Y-%m-%d %H:%M"),
        username=username,
        model_name=model_name,
        session_id=session_id,
    )


def get_user_role(user_id: int) -> str | None:
    """Retourne le rôle actuel d'un compte actif."""
    conn = _get_db_connection()
    try:
        user = conn.execute(
            "SELECT role FROM users WHERE id = ? AND is_active = 1",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()
    return user["role"] if user is not None else None


def handle_get_preferences(handler: Any) -> None:
    """GET /api/preferences : retourne le nom et les préférences du user."""
    from auth import (
        _read_post_body,
        error_response,
        get_authenticated_user_id,
        json_response,
    )

    user_id = get_authenticated_user_id(handler)
    if user_id is None:
        error_response(handler, "Non authentifié", 401)
        return
    conn = _get_db_connection()
    try:
        user = conn.execute(
            "SELECT username FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if user is None:
            error_response(handler, "Non authentifié", 401)
            return
        preferences = citadelle_memory.get_preferences(conn, user_id)
    finally:
        conn.close()
    json_response(
        handler,
        {"username": user["username"], **preferences},
    )


def handle_post_settings_preferences(handler: Any) -> None:
    """POST /settings/preferences : valide et enregistre les préférences."""
    from auth import (
        _read_post_body,
        error_response,
        get_authenticated_user_id,
        json_response,
    )

    user_id = get_authenticated_user_id(handler)
    if user_id is None:
        error_response(handler, "Non authentifié", 401)
        return
    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        error_response(handler, "Requête invalide", 400)
        return
    if content_length <= 0 or content_length > 4096:
        error_response(handler, "Requête invalide", 400)
        return
    try:
        body = json.loads(_read_post_body(handler, content_length).decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        error_response(handler, "JSON invalide", 400)
        return
    if not isinstance(body, dict):
        error_response(handler, "Corps invalide", 400)
        return
    theme = body.get("theme")
    font_size = body.get("font_size")
    if theme not in ("light", "dark"):
        error_response(handler, "Thème invalide", 400)
        return
    if font_size not in ("small", "normal", "large"):
        error_response(handler, "Taille de texte invalide", 400)
        return
    conn = _get_db_connection()
    try:
        if (
            conn.execute(
                "SELECT 1 FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            is None
        ):
            error_response(handler, "Non authentifié", 401)
            return
        set_preferences(conn, user_id, theme, font_size)
        conn.commit()
    finally:
        conn.close()
    json_response(
        handler,
        {"saved": True, "theme": theme, "font_size": font_size},
    )


def handle_post_settings_web_search(handler: Any) -> None:
    """POST /settings/web-search : bascule le setting web_search_enabled."""
    from auth import (
        _read_post_body,
        error_response,
        get_authenticated_user_id,
        json_response,
    )

    user_id = get_authenticated_user_id(handler)
    if user_id is None:
        error_response(handler, "Non authentifié", 401)
        return
    try:
        content_length = int(handler.headers.get("Content-Length", "0"))
    except (TypeError, ValueError):
        error_response(handler, "Requête invalide", 400)
        return
    if content_length <= 0 or content_length > 4096:
        error_response(handler, "Requête invalide", 400)
        return
    try:
        body = json.loads(_read_post_body(handler, content_length).decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        error_response(handler, "JSON invalide", 400)
        return
    if not isinstance(body, dict):
        error_response(handler, "Corps invalide", 400)
        return
    enabled = body.get("enabled")
    if not isinstance(enabled, bool):
        error_response(handler, "Champ enabled invalide", 400)
        return
    conn = _get_db_connection()
    try:
        if (
            conn.execute(
                "SELECT 1 FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            is None
        ):
            error_response(handler, "Non authentifié", 401)
            return
        set_setting(
            WEB_SEARCH_SETTING_KEY,
            "1" if enabled else "0",
            db_path=citadelle_memory.DB_PATH,
        )
    finally:
        conn.close()
    json_response(
        handler,
        {"saved": True, "web_search_enabled": enabled},
    )

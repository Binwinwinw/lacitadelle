"""Verify the model exposed by a local llamafile server."""

from __future__ import annotations

import argparse
import json
import os
import socket
import sqlite3
import sys
import urllib.error
import urllib.request
from pathlib import Path

from citadelle_memory import get_setting, migrate_to_v7, set_setting
from paths import get_assets_dir, get_bundle_dir, is_frozen
from security_log import log_security

PROJECT_ROOT = get_bundle_dir()
DEFAULT_MODEL_FILENAME = "Qwen3.5-2B-Q4_K_M.gguf"
if is_frozen():
    DEFAULT_MODEL = get_assets_dir() / DEFAULT_MODEL_FILENAME
else:
    DEFAULT_MODEL = (
        PROJECT_ROOT
        / "dev"
        / "tools"
        / "vendor"
        / "llamafile"
        / DEFAULT_MODEL_FILENAME
    )
DEFAULT_MODEL_PATH = str(DEFAULT_MODEL)
CURRENT_MODEL_FILE = (
    get_assets_dir() / ".current_model"
    if is_frozen()
    else PROJECT_ROOT / "dist" / ".current_model"
)
DEFAULT_BASE_URL = "http://127.0.0.1:8080"


class _NoPreviousModel:
    __slots__ = ()


NO_PREVIOUS_MODEL = _NoPreviousModel()


def _normalize_path(path: str) -> str:
    return os.path.normcase(os.path.normpath(path)).replace("\\", "/")


def _normalize_whitelist_path(path: str) -> str:
    resolved = Path(path).expanduser().resolve()
    return os.path.normcase(os.path.normpath(str(resolved))).replace("\\", "/")


def check_whitelist(model_path: str, db_path: Path | None = None) -> bool:
    """Return whether a model path is in the configured allowlist."""
    if not isinstance(model_path, str) or not model_path.strip():
        return False
    try:
        raw_models = get_setting("allowed_models", db_path=db_path)
    except sqlite3.Error as exc:
        sys.stderr.write(
            "[security] Allowed model list could not be read "
            f"({type(exc).__name__})\n"
        )
        log_security(
            "Allowed model list could not be read",
            f"({type(exc).__name__})",
        )
        return False
    if raw_models is None:
        return False
    try:
        models = json.loads(raw_models)
    except json.JSONDecodeError as exc:
        sys.stderr.write(
            "[security] Allowed model list is invalid "
            f"({type(exc).__name__})\n"
        )
        log_security(
            "Allowed model list is invalid",
            f"({type(exc).__name__})",
        )
        return False
    if not isinstance(models, list) or any(
        not isinstance(path, str) or not path.strip() for path in models
    ):
        sys.stderr.write("[security] Allowed model list is invalid\n")
        log_security("Allowed model list is invalid")
        return False

    try:
        normalized_path = _normalize_whitelist_path(model_path)
        normalized_models = {
            _normalize_whitelist_path(path) for path in models
        }
    except (OSError, RuntimeError, ValueError):
        return False
    return normalized_path in normalized_models


def check_model_loaded(
    expected_path: str,
    base_url: str = DEFAULT_BASE_URL,
    timeout: int = 60,
) -> tuple[bool, str]:
    """Return whether /v1/models reports the expected model path."""
    url = f"{base_url.rstrip('/')}/v1/models"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            if getattr(response, "status", 200) != 200:
                return False, "http_error"
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError:
        return False, "http_error"
    except TimeoutError:
        return False, "timeout"
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (TimeoutError, socket.timeout)):
            return False, "timeout"
        return False, "http_error"
    except OSError:
        return False, "http_error"
    except (json.JSONDecodeError, UnicodeDecodeError):
        return False, "mismatch"

    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        return False, "mismatch"
    model_id = data[0].get("id")
    if not isinstance(model_id, str) or not expected_path.strip():
        return False, "mismatch"

    expected = _normalize_path(expected_path)
    loaded = _normalize_path(model_id)
    if (
        expected == loaded
        or expected.rsplit("/", 1)[-1] == loaded.rsplit("/", 1)[-1]
    ):
        return True, "ok"
    return False, "mismatch"


def has_current_model_path(db_path: Path | None = None) -> bool:
    current_path = get_setting("current_model_path", db_path=db_path)
    if not current_path:
        return False
    try:
        return Path(current_path).is_file()
    except (OSError, ValueError):
        return False


def set_active_model(
    model_path: str | Path,
    db_path: Path | None = None,
    model_file: Path | None = None,
) -> str:
    """Écrit le modèle actif dans SQLite et dans son miroir de façon atomique."""
    model_path = str(Path(model_path).expanduser())
    target = model_file or CURRENT_MODEL_FILE
    try:
        previous_mirror = target.read_bytes()
    except FileNotFoundError:
        previous_mirror = None

    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        target.write_text(model_path + "\n", encoding="utf-8")
        set_setting("current_model_path", model_path, db_path=db_path)
    except (OSError, sqlite3.Error):
        if previous_mirror is None:
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
        else:
            try:
                target.write_bytes(previous_mirror)
            except OSError as restore_exc:
                sys.stderr.write(
                    "[model] Active model mirror restoration failed "
                    f"({type(restore_exc).__name__})\n"
                )
                raise
        raise
    return model_path


def get_previous_model_path(
    db_path: Path | None = None,
) -> str | _NoPreviousModel:
    previous_path = get_setting("previous_model_path", db_path=db_path)
    return previous_path if previous_path else NO_PREVIOUS_MODEL


def restore_previous_model(
    db_path: Path | None = None,
    model_file: Path | None = None,
    *,
    allow_default: bool = True,
) -> str | _NoPreviousModel:
    """Restore a prior path, optionally retaining the legacy default fallback."""
    previous_path = get_previous_model_path(db_path=db_path)
    if previous_path is NO_PREVIOUS_MODEL:
        if not allow_default:
            return NO_PREVIOUS_MODEL
        model_path = DEFAULT_MODEL
        reason = "modele par défaut"
    else:
        model_path = Path(previous_path).expanduser()
        reason = previous_path
    if (
        not model_path.is_file()
        or not check_whitelist(str(model_path), db_path=db_path)
    ):
        if not allow_default:
            return NO_PREVIOUS_MODEL
        model_path = DEFAULT_MODEL
        reason = "modele par défaut"
        if (
            not model_path.is_file()
            or not check_whitelist(str(model_path), db_path=db_path)
        ):
            return NO_PREVIOUS_MODEL
    model_path = set_active_model(
        model_path,
        db_path=db_path,
        model_file=model_file,
    )
    sys.stderr.write(
        f"[security] Rollback modele: {reason} -> {model_path}\n"
    )
    log_security("Rollback modele", f"{reason} -> {model_path}")
    return model_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--initialize-whitelist", action="store_true")
    actions.add_argument("--has-current-model", action="store_true")
    actions.add_argument("--check", metavar="MODEL_PATH")
    actions.add_argument("--check-whitelist", metavar="MODEL_PATH")
    actions.add_argument("--rollback", action="store_true")
    args = parser.parse_args(argv)

    if args.initialize_whitelist:
        try:
            migrate_to_v7()
        except (OSError, sqlite3.Error, ValueError) as exc:
            print(
                f"[security] Initialisation whitelist refusée ({type(exc).__name__}): {exc}",
                file=sys.stderr,
            )
            log_security(
                "Initialisation whitelist refusée",
                f"({type(exc).__name__}): {exc}",
            )
            return 3
        return 0

    if args.has_current_model:
        try:
            return 0 if has_current_model_path() else 1
        except sqlite3.Error as exc:
            print(
                f"[model] Current model path could not be read "
                f"({type(exc).__name__})",
                file=sys.stderr,
            )
            return 2

    if args.check_whitelist is not None:
        if check_whitelist(args.check_whitelist):
            return 0
        print(
            "[security] Modèle absent de la whitelist: "
            f"{args.check_whitelist}",
            file=sys.stderr,
        )
        log_security("Modèle absent de la whitelist", args.check_whitelist)
        return 1

    if args.rollback:
        try:
            model_path = restore_previous_model(allow_default=False)
            if model_path is NO_PREVIOUS_MODEL:
                print(
                    "[security] rollback refusé : aucun modèle antérieur valide",
                    file=sys.stderr,
                )
                log_security(
                    "rollback refusé : aucun modèle antérieur valide"
                )
                return 3
        except (OSError, sqlite3.Error) as exc:
            print(
                f"Rollback impossible ({type(exc).__name__}).",
                file=sys.stderr,
            )
            return 2
        print(f"Chemin de rollback enregistré : {model_path}")
        return 0

    loaded, status = check_model_loaded(args.check)
    print(status)
    return 0 if loaded else 1


if __name__ == "__main__":
    sys.exit(main())

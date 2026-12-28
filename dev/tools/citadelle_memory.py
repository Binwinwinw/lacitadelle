#!/usr/bin/env python3
"""citadelle_memory : couche SQLite pour la mémoire des conversations.

En développement, la base est `citadelle_data/memory.db` à la racine.
En mode PyInstaller, elle est dans le dossier utilisateur de La Citadelle.
Tables principales : users, sessions, messages, preferences et
inference_metrics.

Voir dev/docs/MEMORY_CONTRACT.md pour le schéma détaillé.
La table historique `lacitadelle` est documentée pour la V2, non implémentée.

Aucune dépendance externe. Python 3.10+ requis.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import sqlite3
import string
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from paths import get_assets_dir, get_bundle_dir, get_data_dir, is_frozen
from tokenizer import count_tokens

PROJECT_ROOT = get_bundle_dir()
logger = logging.getLogger(__name__)
CITADELLE_DATA_DIR = (
    get_data_dir() / "citadelle_data" if is_frozen()
    else PROJECT_ROOT / "citadelle_data"
)
DB_PATH = CITADELLE_DATA_DIR / "memory.db"
if is_frozen():
    INTEGRATED_MODEL_GGUF = get_assets_dir() / "Qwen3.5-2B-Q4_K_M.gguf"
else:
    INTEGRATED_MODEL_GGUF = (
        PROJECT_ROOT
        / "dev"
        / "tools"
        / "vendor"
        / "llamafile"
        / "Qwen3.5-2B-Q4_K_M.gguf"
    )
SHA256_INTEGRATED_MODEL_GGUF = (
    "aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223"
)

# Utilisateur par défaut
DEFAULT_USERNAME = "lacitadelle"

# Schéma SQL V1
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('user','assistant','system')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    metadata TEXT,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);
"""

SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_SALT_BYTES = 16
SCRYPT_HASH_BYTES = 32

SCHEMA_V3_SQL = """
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','admin')),
    is_active INTEGER NOT NULL DEFAULT 1,
    must_change_password INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    last_login_at TEXT
);

CREATE TABLE sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('user','assistant','system')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    metadata TEXT,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);
"""

SCHEMA_PREFERENCES_SQL = """
CREATE TABLE IF NOT EXISTS preferences (
    user_id INTEGER PRIMARY KEY,
    theme TEXT NOT NULL DEFAULT 'light'
        CHECK (theme IN ('light', 'dark')),
    font_size TEXT NOT NULL DEFAULT 'normal'
        CHECK (font_size IN ('small', 'normal', 'large')),
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
"""

SCHEMA_INFERENCE_METRICS_SQL = """
CREATE TABLE IF NOT EXISTS inference_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    session_id INTEGER,
    timestamp TEXT NOT NULL,
    duration_ms INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('ok','error','timeout')),
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE SET NULL
);
"""

SCHEMA_SETTINGS_SQL = """
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _users_has_password_hash(conn: sqlite3.Connection) -> bool:
    """Détecte si le schéma V3 est déjà appliqué."""
    rows = conn.execute("PRAGMA table_info(users)").fetchall()
    return any(row["name"] == "password_hash" for row in rows)


def migrate_to_v3(db_path: Path | None = None) -> None:
    """Remplace le schéma V2 par V3, après sauvegarde des données existantes."""
    database_path = Path(db_path or DB_PATH)
    with _connect(database_path) as conn:
        if _users_has_password_hash(conn):
            return
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        row_counts = {
            table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("messages", "sessions", "users")
            if table in tables
        }
        if any(row_counts.values()):
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup_path = database_path.with_suffix(
                f".db.backup-{timestamp}"
            )
            collision = 1
            while backup_path.exists():
                backup_path = database_path.with_suffix(
                    f".db.backup-{timestamp}-{collision}"
                )
                collision += 1
            conn.execute("VACUUM INTO ?", (str(backup_path),))
            logging.getLogger(__name__).info(
                "Migration V3 : backup créé à %s",
                backup_path,
            )
        conn.execute("PRAGMA foreign_keys = OFF")
        try:
            conn.executescript(
                "BEGIN;"
                "DROP TABLE IF EXISTS messages;"
                "DROP TABLE IF EXISTS sessions;"
                "DROP TABLE IF EXISTS users;"
                + SCHEMA_V3_SQL
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.execute("PRAGMA foreign_keys = ON")


def hash_password(password: str) -> str:
    """Hash scrypt avec les paramètres V3."""
    if not isinstance(password, str) or not password:
        raise ValueError("Mot de passe vide")
    salt = os.urandom(SCRYPT_SALT_BYTES)
    password_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_HASH_BYTES,
    )
    return (
        f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}$"
        f"{salt.hex()}${password_hash.hex()}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    """Vérifie un hash scrypt V3; rejette les formats ou paramètres invalides."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False
    try:
        n, r, p = map(int, parts[1:4])
        salt = bytes.fromhex(parts[4])
        expected = bytes.fromhex(parts[5])
    except ValueError:
        return False
    if (
        (n, r, p) != (SCRYPT_N, SCRYPT_R, SCRYPT_P)
        or len(salt) != SCRYPT_SALT_BYTES
        or len(expected) != SCRYPT_HASH_BYTES
    ):
        return False
    try:
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected),
        )
    except (ValueError, MemoryError):
        return False
    return hmac.compare_digest(actual, expected)


def generate_strong_password(length: int = 16) -> str:
    """Génère un mot de passe contenant les quatre catégories requises."""
    if not isinstance(length, int) or length < 16:
        raise ValueError("Longueur minimale : 16")
    lowercase = string.ascii_lowercase
    uppercase = string.ascii_uppercase
    digits = string.digits
    symbols = "!@#$%^&*"
    alphabet = lowercase + uppercase + digits + symbols
    password_chars = [
        secrets.choice(lowercase),
        secrets.choice(uppercase),
        secrets.choice(digits),
        secrets.choice(symbols),
    ]
    password_chars.extend(
        secrets.choice(alphabet) for _ in range(length - 4)
    )
    secrets.SystemRandom().shuffle(password_chars)
    return "".join(password_chars)


class MemoryError_(Exception):
    """Erreur attendue de la couche mémoire."""


def _utcnow() -> str:
    """Retourne l'horodatage UTC au format ISO 8601."""
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def _connect(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Contexte de connexion SQLite avec fermeture garantie."""
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def migrate_to_v4(db_path: Path | None = None) -> None:
    """Ajoute la table des préférences utilisateur de façon idempotente."""
    with _connect(db_path) as conn:
        conn.executescript(SCHEMA_PREFERENCES_SQL)


def migrate_to_v5(db_path: Path | None = None) -> None:
    """Ajoute la table des métadonnées d'inférence de façon idempotente."""
    with _connect(db_path) as conn:
        conn.executescript(SCHEMA_INFERENCE_METRICS_SQL)


def migrate_to_v6(db_path: Path | None = None) -> None:
    """Ajoute la table des paramètres runtime de façon idempotente."""
    with _connect(db_path) as conn:
        conn.executescript(SCHEMA_SETTINGS_SQL)


def migrate_to_v7(
    db_path: Path | None = None,
    integrated_model_path: Path | None = None,
) -> bool:
    """Initialise la whitelist de première installation avec le GGUF vérifié.

    Le modèle intégré (Qwen3-4B) est toujours présent dans la whitelist,
    même si d'autres modèles y figurent déjà, afin que le rollback puisse
    toujours y revenir.
    """
    migrate_to_v6(db_path)
    model_path = integrated_model_path or INTEGRATED_MODEL_GGUF
    if not model_path.is_file():
        return False

    digest = hashlib.sha256()
    with model_path.open("rb") as model_file:
        for chunk in iter(lambda: model_file.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != SHA256_INTEGRATED_MODEL_GGUF:
        raise ValueError("SHA-256 invalide pour le GGUF intégré.")

    raw_models = get_setting("allowed_models", db_path=db_path)
    models: list[str] = []
    if raw_models is not None:
        try:
            models = json.loads(raw_models)
        except json.JSONDecodeError as exc:
            raise ValueError("La whitelist de modèles est invalide.") from exc
        if not isinstance(models, list):
            raise ValueError("La whitelist de modèles doit être une liste.")

    model_str = str(model_path.resolve())
    if model_str not in models:
        models.append(model_str)
        set_setting(
            "allowed_models",
            json.dumps(models),
            db_path=db_path,
        )
    return True


def migrate_to_v8(db_path: Path | None = None) -> None:
    """Ajoute le nom du modèle aux métriques d'inférence, sans perte de données."""
    migrate_to_v5(db_path)
    with _connect(db_path) as conn:
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(inference_metrics)")
        }
        if "model_name" not in columns:
            conn.execute(
                "ALTER TABLE inference_metrics ADD COLUMN model_name TEXT"
            )


def migrate_to_v9(db_path: Path | None = None) -> bool:
    """Retire Llama-3.2-3B de la whitelist (KO documenté)."""
    migrate_to_v8(db_path)
    raw_models = get_setting("allowed_models", db_path=db_path)
    if raw_models is None:
        return False
    try:
        models = json.loads(raw_models)
    except json.JSONDecodeError:
        return False
    if not isinstance(models, list) or any(
        not isinstance(model_path, str) for model_path in models
    ):
        return False

    filtered_models = [
        model_path
        for model_path in models
        if "llama-3.2-3b" not in model_path.lower()
    ]
    if len(filtered_models) == len(models):
        return False

    set_setting(
        "allowed_models",
        json.dumps(filtered_models),
        db_path=db_path,
    )
    return True


def migrate_to_v10(db_path: Path | None = None) -> bool:
    """Retire les 3 modèles KO (qwen2.5-3b, Mistral-Nemo-12B, Gemma-2-9B) de la whitelist."""
    migrate_to_v9(db_path)
    raw_models = get_setting("allowed_models", db_path=db_path)
    if raw_models is None:
        return False
    try:
        models = json.loads(raw_models)
    except json.JSONDecodeError:
        return False
    if not isinstance(models, list) or any(
        not isinstance(model_path, str) for model_path in models
    ):
        return False

    excluded = ("qwen2.5-3b", "mistral-nemo-12b", "gemma-2-9b")
    filtered_models = [
        model_path
        for model_path in models
        if not any(model_name in model_path.lower() for model_name in excluded)
    ]
    if len(filtered_models) == len(models):
        return False

    set_setting(
        "allowed_models",
        json.dumps(filtered_models),
        db_path=db_path,
    )
    return True


def migrate_to_v11(db_path: Path | None = None) -> None:
    """Ajoute le stockage des documents attachés aux conversations."""
    with _connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS conversation_documents ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "session_id INTEGER NOT NULL, "
            "user_id INTEGER NOT NULL, "
            "content TEXT NOT NULL, "
            "metadata JSON NOT NULL, "
            "created_at TEXT NOT NULL, "
            "FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE, "
            "FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE)"
        )
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "idx_conversation_documents_session_id "
            "ON conversation_documents(session_id)"
        )


def migrate_to_v12(db_path: Path | None = None) -> None:
    """Ajoute l'audit des suppressions sans conserver le texte documentaire."""
    with _connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS audit_log ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "timestamp TEXT NOT NULL, "
            "table_name TEXT NOT NULL, "
            "action TEXT NOT NULL, "
            "row_id INTEGER NOT NULL, "
            "user_id INTEGER, "
            "session_id INTEGER, "
            "old_data JSON NOT NULL)"
        )
        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS audit_conversation_documents_delete
            AFTER DELETE ON conversation_documents
            BEGIN
                INSERT INTO audit_log
                    (timestamp, table_name, action, row_id, user_id,
                     session_id, old_data)
                VALUES
                    (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                     'conversation_documents', 'DELETE', OLD.id, OLD.user_id,
                     OLD.session_id,
                     json_object(
                         'id', OLD.id,
                         'session_id', OLD.session_id,
                         'user_id', OLD.user_id,
                         'metadata', CASE
                             WHEN json_valid(OLD.metadata) THEN json(OLD.metadata)
                             ELSE json_quote(OLD.metadata)
                         END,
                         'created_at', OLD.created_at,
                         'content_redacted', json('true')
                     ));
            END
            """
        )
        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS audit_sessions_delete
            AFTER DELETE ON sessions
            BEGIN
                INSERT INTO audit_log
                    (timestamp, table_name, action, row_id, user_id,
                     session_id, old_data)
                VALUES
                    (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                     'sessions', 'DELETE', OLD.id, OLD.user_id, OLD.id,
                     json_object(
                         'id', OLD.id,
                         'user_id', OLD.user_id,
                         'title', OLD.title,
                         'created_at', OLD.created_at,
                         'updated_at', OLD.updated_at
                     ));
            END
            """
        )


def migrate_to_v13(db_path: Path | None = None) -> None:
    """Ajoute l'identité de l'acteur aux événements d'audit."""
    migrate_to_v12(db_path)
    with _connect(db_path) as conn:
        audit_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(audit_log)")
        }
        if "actor_id" not in audit_columns:
            conn.execute("ALTER TABLE audit_log ADD COLUMN actor_id INTEGER")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS audit_actor_context ("
            "id INTEGER PRIMARY KEY CHECK(id = 1), "
            "actor_id INTEGER)"
        )
        conn.execute(
            "INSERT OR IGNORE INTO audit_actor_context (id, actor_id) "
            "VALUES (1, NULL)"
        )
        conn.execute(
            "UPDATE audit_actor_context SET actor_id = NULL WHERE id = 1"
        )
        triggers = {
            row["name"]: row["sql"] or ""
            for row in conn.execute(
                "SELECT name, sql FROM sqlite_master "
                "WHERE type = 'trigger' AND name IN ("
                "'audit_conversation_documents_delete', 'audit_sessions_delete')"
            )
        }
        if any(
            "audit_actor_context" not in triggers.get(name, "")
            for name in (
                "audit_conversation_documents_delete",
                "audit_sessions_delete",
            )
        ):
            conn.execute(
                "DROP TRIGGER IF EXISTS audit_conversation_documents_delete"
            )
            conn.execute("DROP TRIGGER IF EXISTS audit_sessions_delete")
            conn.execute(
                """
                CREATE TRIGGER audit_conversation_documents_delete
                AFTER DELETE ON conversation_documents
                BEGIN
                    INSERT INTO audit_log
                        (timestamp, table_name, action, row_id, user_id,
                         session_id, old_data, actor_id)
                    VALUES
                        (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                         'conversation_documents', 'DELETE', OLD.id, OLD.user_id,
                         OLD.session_id,
                         json_object(
                             'id', OLD.id,
                             'session_id', OLD.session_id,
                             'user_id', OLD.user_id,
                             'metadata', CASE
                                 WHEN json_valid(OLD.metadata)
                                     THEN json(OLD.metadata)
                                 ELSE json_quote(OLD.metadata)
                             END,
                             'created_at', OLD.created_at,
                             'content_redacted', json('true')
                         ),
                         (SELECT actor_id FROM audit_actor_context WHERE id = 1));
                END
                """
            )
            conn.execute(
                """
                CREATE TRIGGER audit_sessions_delete
                AFTER DELETE ON sessions
                BEGIN
                    INSERT INTO audit_log
                        (timestamp, table_name, action, row_id, user_id,
                         session_id, old_data, actor_id)
                    VALUES
                        (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                         'sessions', 'DELETE', OLD.id, OLD.user_id, OLD.id,
                         json_object(
                             'id', OLD.id,
                             'user_id', OLD.user_id,
                             'title', OLD.title,
                             'created_at', OLD.created_at,
                             'updated_at', OLD.updated_at
                         ),
                         (SELECT actor_id FROM audit_actor_context WHERE id = 1));
                END
                """
            )


def migrate_to_v14(db_path: Path | None = None) -> None:
    """Ajoute les métadonnées de requête sans modifier les lignes existantes."""
    migrate_to_v8(db_path)
    new_columns = (
        ("finish_reason", "TEXT"),
        ("thinking", "INTEGER"),
        ("max_tokens", "INTEGER"),
        ("stream", "INTEGER"),
        ("response_chars", "INTEGER"),
        ("interrupted", "INTEGER"),
        ("suspected_loop", "INTEGER"),
        ("error_category", "TEXT"),
    )
    with _connect(db_path) as conn:
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(inference_metrics)")
        }
        for name, column_type in new_columns:
            if name not in columns:
                conn.execute(
                    f"ALTER TABLE inference_metrics "
                    f"ADD COLUMN {name} {column_type}"
                )


def migrate_to_v15(db_path: Path | None = None) -> None:
    """Ajoute les longueurs de raisonnement et l'indicateur documentaire."""
    migrate_to_v14(db_path)
    with _connect(db_path) as conn:
        columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(inference_metrics)")
        }
        for name in ("reasoning_chars", "has_document"):
            if name not in columns:
                conn.execute(
                    f"ALTER TABLE inference_metrics ADD COLUMN {name} INTEGER"
                )


def migrate_to_v16(db_path: Path | None = None) -> None:
    """Ajoute l'index (session_id, created_at) sur messages pour les historiques longs."""
    migrate_to_v15(db_path)
    with _connect(db_path) as conn:
        conn.executescript(
            "CREATE INDEX IF NOT EXISTS idx_messages_session_created "
            "ON messages(session_id, created_at)"
        )


def set_audit_actor(conn: sqlite3.Connection, actor_id: int | None) -> None:
    """Définit l'acteur dans la transaction BEGIN IMMEDIATE du DELETE."""
    conn.execute(
        "UPDATE audit_actor_context SET actor_id = ? WHERE id = 1",
        (actor_id,),
    )


def log_deleted_conversation_document(
    document_id: int,
    session_id: int,
    user_id: int,
) -> None:
    """Journalise les identifiants d'un document supprimé, sans son contenu."""
    logger.info(
        "DELETE conversation_documents: id=%s, session_id=%s, user_id=%s",
        document_id,
        session_id,
        user_id,
    )


def log_deleted_session(session_id: int, user_id: int) -> None:
    """Journalise les identifiants d'une session supprimée."""
    logger.info("DELETE sessions: id=%s, user_id=%s", session_id, user_id)


def get_setting(
    key: str,
    default: str | None = None,
    db_path: Path | None = None,
) -> str | None:
    """Retourne un paramètre, ou sa valeur par défaut s'il est absent."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = ?",
            (key,),
        ).fetchone()
    return row["value"] if row is not None else default


def set_setting(
    key: str,
    value: str,
    db_path: Path | None = None,
) -> None:
    """Crée ou met à jour un paramètre runtime."""
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO settings (key, value, updated_at) "
            "VALUES (?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET "
            "value = excluded.value, "
            "updated_at = excluded.updated_at",
            (key, value, _utcnow()),
        )


def record_inference(
    user_id: int,
    session_id: int | None,
    duration_ms: int,
    status: str,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
    db_path: Path | None = None,
    model_name: str | None = None,
    finish_reason: str | None = None,
    thinking: int | None = None,
    max_tokens: int | None = None,
    stream: int | None = None,
    response_chars: int | None = None,
    interrupted: int | None = None,
    suspected_loop: int | None = None,
    error_category: str | None = None,
    reasoning_chars: int | None = None,
    has_document: int | None = None,
) -> None:
    """Enregistre uniquement les métadonnées non sensibles d'une inférence."""
    if not isinstance(finish_reason, str) or finish_reason not in {
        "stop",
        "length",
        "content_filter",
        "tool_calls",
        "function_call",
    }:
        finish_reason = None
    if not isinstance(error_category, str) or error_category not in {
        "timeout",
        "connection",
        "http",
    }:
        error_category = None
    if (
        not isinstance(reasoning_chars, int)
        or isinstance(reasoning_chars, bool)
        or reasoning_chars < 0
    ):
        reasoning_chars = None
    if (
        has_document is not None
        and (
            not isinstance(has_document, int)
            or isinstance(has_document, bool)
            or has_document not in (0, 1)
        )
    ):
        has_document = None
    with _connect(db_path) as conn:
        conn.execute(
            "INSERT INTO inference_metrics "
            "(user_id, session_id, timestamp, duration_ms, status, "
            "prompt_tokens, completion_tokens, model_name, finish_reason, "
            "thinking, max_tokens, stream, response_chars, interrupted, "
            "suspected_loop, error_category, reasoning_chars, has_document) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                user_id,
                session_id,
                _utcnow(),
                duration_ms,
                status,
                prompt_tokens,
                completion_tokens,
                model_name,
                finish_reason,
                thinking,
                max_tokens,
                stream,
                response_chars,
                interrupted,
                suspected_loop,
                error_category,
                reasoning_chars,
                has_document,
            ),
        )


def init_db(db_path: Path | None = None) -> None:
    """Initialise la base et crée les tables si absentes."""
    with _connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
    migrate_to_v4(db_path)
    migrate_to_v5(db_path)
    migrate_to_v6(db_path)
    migrate_to_v8(db_path)
    migrate_to_v9(db_path)
    migrate_to_v10(db_path)
    migrate_to_v11(db_path)
    migrate_to_v13(db_path)
    migrate_to_v14(db_path)
    migrate_to_v15(db_path)
    migrate_to_v16(db_path)


def get_preferences(
    conn: sqlite3.Connection,
    user_id: int,
) -> dict[str, str]:
    """Retourne les préférences du user, ou les valeurs par défaut."""
    row = conn.execute(
        "SELECT theme, font_size FROM preferences WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    if row is None:
        return {"theme": "light", "font_size": "normal"}
    return dict(row)


def set_preferences(
    conn: sqlite3.Connection,
    user_id: int,
    theme: str,
    font_size: str,
) -> None:
    """Crée ou met à jour les préférences d'un user."""
    if theme not in ("light", "dark"):
        raise ValueError("Thème invalide")
    if font_size not in ("small", "normal", "large"):
        raise ValueError("Taille de texte invalide")
    conn.execute(
        "INSERT INTO preferences (user_id, theme, font_size, updated_at) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET "
        "theme = excluded.theme, "
        "font_size = excluded.font_size, "
        "updated_at = excluded.updated_at",
        (user_id, theme, font_size, _utcnow()),
    )


def ensure_default_user(db_path: Path | None = None) -> int:
    """Crée l'utilisateur par défaut s'il n'existe pas. Retourne son id."""
    init_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT id FROM users WHERE username = ?",
            (DEFAULT_USERNAME,),
        ).fetchone()
        if row:
            return row["id"]
        cur = conn.execute(
            "INSERT INTO users (username, created_at) VALUES (?, ?)",
            (DEFAULT_USERNAME, _utcnow()),
        )
        return cur.lastrowid


def ensure_admin_exists(
    db_path: Path | None = None,
) -> tuple[bool, str, str | None, str]:
    """Crée le compte admin initial s'il n'existe aucun admin actif."""
    with _connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        admin = conn.execute(
            "SELECT username FROM users "
            "WHERE role = 'admin' AND is_active = 1 LIMIT 1"
        ).fetchone()
        if admin is not None:
            username = admin["username"]
            return False, username, None, f"Admin existant : {username}"

        username = "superadmin"
        password = generate_strong_password()
        conn.execute(
            "INSERT INTO users "
            "(username, password_hash, role, is_active, "
            "must_change_password, created_at, last_login_at) "
            "VALUES (?, ?, 'admin', 1, 1, ?, NULL)",
            (username, hash_password(password), _utcnow()),
        )
        return True, username, password, "Admin 'superadmin' créé."


def create_session(
    title: str | None = None,
    db_path: Path | None = None,
) -> int:
    """Crée une nouvelle session pour l'utilisateur par défaut."""
    user_id = ensure_default_user(db_path)
    now = _utcnow()
    with _connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO sessions (user_id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, ?)",
            (user_id, title, now, now),
        )
        return cur.lastrowid


def add_message(
    session_id: int,
    role: str,
    content: str,
    metadata: dict | None = None,
    db_path: Path | None = None,
) -> int:
    """Ajoute un message à une session. Retourne son id.

    role doit être 'user', 'assistant' ou 'system'.
    """
    if role not in ("user", "assistant", "system"):
        raise MemoryError_(f"role invalide : {role}")
    now = _utcnow()
    meta_json = json.dumps(metadata) if metadata else None
    with _connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO messages (session_id, role, content, created_at, metadata) "
            "VALUES (?, ?, ?, ?, ?)",
            (session_id, role, content, now, meta_json),
        )
        # Mettre à jour updated_at de la session
        conn.execute(
            "UPDATE sessions SET updated_at = ? WHERE id = ?",
            (now, session_id),
        )
        return cur.lastrowid


def add_message_pair(
    session_id: int,
    user_content: str,
    assistant_content: str,
    db_path: Path | None = None,
) -> tuple[int, int]:
    """Ajoute la question et la réponse dans une transaction atomique."""
    now = _utcnow()
    with _connect(db_path) as conn:
        message_ids: list[int] = []
        for role, content in (
            ("user", user_content),
            ("assistant", assistant_content),
        ):
            cursor = conn.execute(
                "INSERT INTO messages "
                "(session_id, role, content, created_at, metadata) "
                "VALUES (?, ?, ?, ?, NULL)",
                (session_id, role, content, now),
            )
            if cursor.lastrowid is None:
                raise MemoryError_("Impossible de récupérer l'identifiant du message")
            message_ids.append(cursor.lastrowid)
            conn.execute(
                "UPDATE sessions SET updated_at = ? WHERE id = ?",
                (now, session_id),
            )
        return message_ids[0], message_ids[1]


def get_messages(
    session_id: int,
    limit: int | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Récupère les messages d'une session, ordonnés par created_at.

    Si limit est fourni, retourne les N derniers messages (les plus
    récents), dans l'ordre chronologique.
    """
    with _connect(db_path) as conn:
        if limit is not None:
            rows = conn.execute(
                "SELECT * FROM ("
                "  SELECT * FROM messages WHERE session_id = ? "
                "  ORDER BY created_at DESC LIMIT ?"
                ") ORDER BY created_at ASC",
                (session_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM messages WHERE session_id = ? "
                "ORDER BY created_at ASC",
                (session_id,),
            ).fetchall()
        return [dict(row) for row in rows]


def list_sessions(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Liste toutes les sessions de l'utilisateur par défaut."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT s.*, "
            "  (SELECT COUNT(*) FROM messages m WHERE m.session_id = s.id) as message_count "
            "FROM sessions s ORDER BY s.updated_at DESC",
        ).fetchall()
        return [dict(row) for row in rows]


def delete_session(
    session_id: int,
    db_path: Path | None = None,
    actor_id: int | None = None,
) -> None:
    """Supprime une session et tous ses messages (CASCADE)."""
    user_id = None
    documents = []
    deleted = False
    with _connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        session = conn.execute(
            "SELECT user_id FROM sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
        if session is None:
            return
        user_id = int(session["user_id"])
        documents = conn.execute(
            "SELECT id, session_id, user_id FROM conversation_documents "
            "WHERE session_id = ? AND user_id = ?",
            (session_id, user_id),
        ).fetchall()
        set_audit_actor(conn, actor_id)
        try:
            cursor = conn.execute(
                "DELETE FROM sessions WHERE id = ?",
                (session_id,),
            )
            deleted = cursor.rowcount == 1
        finally:
            set_audit_actor(conn, None)

    if deleted and user_id is not None:
        for document in documents:
            log_deleted_conversation_document(
                int(document["id"]),
                int(document["session_id"]),
                int(document["user_id"]),
            )
        log_deleted_session(session_id, user_id)


def add_conversation_document(
    user_id: int,
    session_id: int,
    content: str,
    metadata: dict[str, Any],
    db_path: Path | None = None,
) -> int | None:
    """Enregistre le document seulement si la session appartient à l'utilisateur."""
    if not isinstance(content, str) or not isinstance(metadata, dict):
        raise TypeError("Le contenu et les métadonnées du document sont invalides.")
    now = _utcnow()
    with _connect(db_path) as conn:
        owner = conn.execute(
            "SELECT 1 FROM sessions WHERE id = ? AND user_id = ?",
            (session_id, user_id),
        ).fetchone()
        if owner is None:
            return None
        cursor = conn.execute(
            "INSERT INTO conversation_documents "
            "(session_id, user_id, content, metadata, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                session_id,
                user_id,
                content,
                json.dumps(metadata, ensure_ascii=False),
                now,
            ),
        )
        conn.execute(
            "UPDATE sessions SET updated_at = ? WHERE id = ?",
            (now, session_id),
        )
        if cursor.lastrowid is None:
            raise MemoryError_("Impossible de récupérer l'identifiant du document.")
        return cursor.lastrowid


def get_conversation_document_for_user(
    user_id: int,
    session_id: int,
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    """Retourne le document de la session seulement à son propriétaire."""
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT d.* FROM conversation_documents d "
            "JOIN sessions s ON s.id = d.session_id AND s.user_id = d.user_id "
            "WHERE d.session_id = ? AND d.user_id = ? AND s.user_id = ?",
            (session_id, user_id, user_id),
        ).fetchone()
        if row is None:
            return None
        document = dict(row)
        document["metadata"] = json.loads(document["metadata"])
        return document


def delete_conversation_document_for_user(
    user_id: int,
    document_id: int,
    db_path: Path | None = None,
    actor_id: int | None = None,
) -> bool:
    """Supprime le document seulement depuis le compte propriétaire."""
    session_id = None
    removed = False
    with _connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        document = conn.execute(
            "SELECT d.session_id FROM conversation_documents d "
            "JOIN sessions s ON s.id = d.session_id "
            "AND s.user_id = d.user_id "
            "WHERE d.id = ? AND d.user_id = ? AND s.user_id = ?",
            (document_id, user_id, user_id),
        ).fetchone()
        if document is None:
            return False
        session_id = int(document["session_id"])
        set_audit_actor(conn, actor_id)
        try:
            cursor = conn.execute(
                "DELETE FROM conversation_documents "
                "WHERE id = ? AND user_id = ? AND EXISTS ("
                "  SELECT 1 FROM sessions s "
                "  WHERE s.id = conversation_documents.session_id "
                "  AND s.user_id = conversation_documents.user_id"
                ")",
                (document_id, user_id),
            )
            removed = cursor.rowcount == 1
        finally:
            set_audit_actor(conn, None)

    if removed and session_id is not None:
        log_deleted_conversation_document(document_id, session_id, user_id)
    return removed


def list_sessions_for_user(
    user_id: int,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Liste les sessions appartenant à un utilisateur donné."""
    with _connect(db_path) as conn:
        rows = conn.execute(
            "SELECT s.*, "
            "  (SELECT COUNT(*) FROM messages m WHERE m.session_id = s.id) "
            "  AS message_count "
            "FROM sessions s "
            "WHERE s.user_id = ? "
            "ORDER BY s.updated_at DESC",
            (user_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_session_for_user(
    user_id: int,
    session_id: int,
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    """Retourne la session si elle appartient à l'utilisateur, sinon None.

    Ne révèle pas l'existence d'une session appartenant à un autre user.
    """
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE id = ? AND user_id = ?",
            (session_id, user_id),
        ).fetchone()
        return dict(row) if row else None


def get_messages_for_user(
    user_id: int,
    session_id: int,
    limit: int | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Récupère les messages d'une session si elle appartient à l'utilisateur.

    Retourne [] si la session n'existe pas ou appartient à un autre user.
    """
    if get_session_for_user(user_id, session_id, db_path) is None:
        return []
    return get_messages(session_id, limit=limit, db_path=db_path)


def get_messages_for_user_within_token_budget(
    user_id: int,
    session_id: int,
    max_tokens: int = 8000,
    db_path: Path | None = None,
    model: str = "local",
) -> list[dict]:
    """Lit les messages récents dans la limite de tokens.

    Utilise tiktoken si le modèle est reconnu; sinon le fallback documenté
    par tokenizer.count_tokens reste une approximation.
    Tricote depuis le plus récent, aligne sur user/assistant (jamais orphelin).
    """
    messages = get_messages_for_user(user_id, session_id, limit=200, db_path=db_path)
    selected = []
    total_tokens = 0
    for msg in reversed(messages):
        tokens = count_tokens(msg["content"], model)
        if total_tokens + tokens > max_tokens:
            break
        selected.insert(0, msg)
        total_tokens += tokens
    # Aligner : le premier doit être 'user' (sinon retirer jusqu'au 1er user)
    while selected and selected[0]["role"] != "user":
        selected.pop(0)
    return selected


def create_session_for_user(
    user_id: int,
    title: str | None = None,
    db_path: Path | None = None,
) -> int:
    """Crée une session pour un user_id donné.

    Contrairement à create_session (V1), ne crée pas d'utilisateur
    par défaut : l'utilisateur doit exister.
    """
    now = _utcnow()
    with _connect(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO sessions (user_id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, ?)",
            (user_id, title, now, now),
        )
        if cursor.lastrowid is None:
            raise MemoryError_("Impossible de récupérer l'identifiant de session")
        return cursor.lastrowid

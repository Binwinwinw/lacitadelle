import importlib
import json
import sqlite3
import sys
import urllib.error
import urllib.request
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import pytest

TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR))
sys.path.insert(0, str(TESTS_DIR.parent / "tools"))

citadelle_memory = importlib.import_module("citadelle_memory")
login_server = importlib.import_module("login_server")
chat = importlib.import_module("chat")
settings = importlib.import_module("settings")
extract_text = importlib.import_module("nodes.extract_text")
test_helpers = importlib.import_module("_helpers")
SESSION_COOKIE_NAME = test_helpers.SESSION_COOKIE_NAME
api_post = test_helpers.api_post
api_test_context = test_helpers.api_test_context
create_test_user = test_helpers.create_test_user
login_as = test_helpers.login_as
open_no_redirect = test_helpers.open_no_redirect


@pytest.fixture(autouse=True)
def isolate_local_model_profile_config(tmp_path, monkeypatch):
    local_path = tmp_path / "llamafile_config.local.json"
    monkeypatch.setattr(
        login_server,
        "_local_model_profile_config_path",
        lambda: local_path,
    )
    yield local_path


def test_profile_tests_use_temporary_local_config_path(
    isolate_local_model_profile_config,
):
    assert isolate_local_model_profile_config.parent != (
        citadelle_memory.CITADELLE_DATA_DIR
    )


def _upload(
    opener,
    base_url: str,
    token: str,
    session_id: int,
    filename: str,
    content: bytes,
    *,
    add_csrf: bool = True,
):
    boundary = b"CitadelleBoundary7f5a"
    body = (
        b"--" + boundary + b"\r\n"
        b'Content-Disposition: form-data; name="session_id"\r\n\r\n'
        + str(session_id).encode("ascii")
        + b"\r\n--"
        + boundary
        + b"\r\nContent-Disposition: form-data; name=\"file\"; "
        + f'filename="{filename}"'.encode()
        + b"\r\nContent-Type: text/markdown; charset=utf-8\r\n\r\n"
        + content
        + b"\r\n--"
        + boundary
        + b"--\r\n"
    )
    request = urllib.request.Request(
        f"{base_url}/api/chat/upload",
        data=body,
        headers={
            "Cookie": f"{SESSION_COOKIE_NAME}={token}",
            "Content-Type": (
                "multipart/form-data; boundary="
                + boundary.decode("ascii")
            ),
        },
        method="POST",
    )
    if add_csrf:
        return open_no_redirect(opener, request)
    try:
        return opener.open(request, timeout=5)
    except urllib.error.HTTPError as response:
        return response


def _delete_document(opener, base_url: str, token: str, document_id: int):
    request = urllib.request.Request(
        f"{base_url}/api/chat/document/{document_id}",
        headers={
            "Cookie": f"{SESSION_COOKIE_NAME}={token}",
            "X-CSRF-Token": login_server.csrf_token_for_session(token),
        },
        method="DELETE",
    )
    return open_no_redirect(opener, request)


def _get_upload_capabilities(opener, base_url: str, session_cookie: str | None = None):
    headers = (
        {"Cookie": f"{SESSION_COOKIE_NAME}={session_cookie}"}
        if session_cookie is not None
        else {}
    )
    request = urllib.request.Request(
        f"{base_url}/api/chat/upload/capabilities",
        headers=headers,
    )
    return open_no_redirect(opener, request)


def _json_response(response) -> dict:
    try:
        return json.loads(response.read().decode("utf-8"))
    finally:
        response.close()


def _new_session(user_id: int, db_path: Path) -> int:
    return citadelle_memory.create_session_for_user(user_id, db_path=db_path)


def _write_model_profiles_config(tmp_path, profiles: dict) -> Path:
    config_path = tmp_path / "llamafile_config.json"
    config_path.write_text(
        json.dumps({"model_profiles": profiles}),
        encoding="utf-8",
    )
    return config_path


def test_ornith_chat_profile_is_loaded_from_configuration(
    tmp_path,
    monkeypatch,
):
    profile_config = _write_model_profiles_config(
        tmp_path,
        {
            "Ornith-1.5-9B-Q4_K_M.gguf": {
                "context_budget_tokens": 16_000,
                "max_response_tokens": 4_096,
                "thinking_toggle": True,
            },
        },
    )
    monkeypatch.setattr(settings, "MODEL_PROFILE_CONFIG_PATH", profile_config)

    profile = login_server._get_chat_model_profile(
        "Ornith-1.5-9B-Q4_K_M.gguf"
    )

    assert profile.context_budget_tokens == 16_000
    assert profile.max_response_tokens == 4_096
    assert profile.thinking_toggle is True


def test_model_without_profile_uses_legacy_chat_defaults(
    tmp_path,
    monkeypatch,
):
    profile_config = tmp_path / "llamafile_config.json"
    profile_config.write_text(
        json.dumps({"version": "0.10.6", "assets": {}}),
        encoding="utf-8",
    )
    monkeypatch.setattr(settings, "MODEL_PROFILE_CONFIG_PATH", profile_config)

    profile = login_server._get_chat_model_profile("unconfigured.gguf")

    assert profile.context_budget_tokens == 8_000
    assert profile.max_response_tokens == 2_048
    assert profile.thinking_toggle is False


def test_document_chat_history_budget_subtracts_fixed_and_response_tokens():
    profile = login_server._get_chat_model_profile(
        "Ornith-1.5-9B-Q4_K_M.gguf"
    )

    assert login_server._get_document_chat_history_budget(
        profile,
        fixed_tokens=3_500,
    ) == 8_404
    assert login_server._get_document_chat_history_budget(
        profile,
        fixed_tokens=12_000,
    ) is None


def test_v11_migration_is_idempotent_and_preserves_existing_messages(tmp_path):
    db_path = tmp_path / "chat-documents.db"
    citadelle_memory.migrate_to_v3(db_path)
    citadelle_memory.migrate_to_v4(db_path)
    citadelle_memory.migrate_to_v5(db_path)
    citadelle_memory.migrate_to_v6(db_path)
    citadelle_memory.migrate_to_v8(db_path)
    citadelle_memory.migrate_to_v9(db_path)
    citadelle_memory.migrate_to_v10(db_path)
    citadelle_memory.set_setting(
        "allowed_models",
        '["keep-this-model.gguf"]',
        db_path=db_path,
    )
    user_id = create_test_user(db_path, "alice", "secret123")
    session_id = _new_session(user_id, db_path)
    citadelle_memory.add_message(
        session_id,
        "user",
        "historique conservé",
        db_path=db_path,
    )

    citadelle_memory.migrate_to_v11(db_path)
    document_id = citadelle_memory.add_conversation_document(
        user_id,
        session_id,
        "document avant répétition migration",
        {"file_name": "notes.md"},
        db_path=db_path,
    )
    citadelle_memory.migrate_to_v11(db_path)

    with closing(sqlite3.connect(db_path)) as conn:
        assert conn.execute(
            "SELECT content FROM messages WHERE session_id = ?",
            (session_id,),
        ).fetchone() == ("historique conservé",)
        assert conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name = 'conversation_documents'"
        ).fetchone() == ("conversation_documents",)
        assert conn.execute(
            "SELECT value FROM settings WHERE key = 'allowed_models'"
        ).fetchone() == ('["keep-this-model.gguf"]',)
        assert conn.execute(
            "SELECT content FROM conversation_documents WHERE id = ?",
            (document_id,),
        ).fetchone() == ("document avant répétition migration",)
        indexes = conn.execute(
            "PRAGMA index_list(conversation_documents)"
        ).fetchall()
        assert any(row[2] == 1 for row in indexes)


def test_markdown_extraction_checks_utf8_size_and_classification(tmp_path):
    markdown = tmp_path / "notes.md"
    markdown.write_bytes("contenu UTF-8 é".encode())

    content, metadata = extract_text.extract_markdown_document(
        markdown,
        "user",
    )

    assert content == "contenu UTF-8 é"
    assert metadata["file_name"] == "notes.md"
    assert metadata["classification"] == "public"

    markdown.write_bytes(b"\xff")
    with pytest.raises(extract_text.ExtractTextError):
        extract_text.extract_markdown_document(markdown, "user")

    markdown.write_bytes(b"x" * 200_001)
    with pytest.raises(extract_text.ExtractTextError):
        extract_text.extract_markdown_document(markdown, "user")


def test_sensitive_markdown_is_admin_only_and_critical_is_refused(tmp_path):
    sensitive = tmp_path / ".env.private.md"
    sensitive.write_text("secret text", encoding="utf-8")

    with pytest.raises(PermissionError):
        extract_text.extract_markdown_document(sensitive, "user")

    content, metadata = extract_text.extract_markdown_document(
        sensitive,
        "admin",
    )
    assert content == "secret text"
    assert metadata["classification"] == "sensitive"

    sensitive.write_bytes(b"MZ executable marker")
    with pytest.raises(PermissionError):
        extract_text.extract_markdown_document(sensitive, "admin")


def test_long_document_uses_bounded_document_scoped_retrieval():
    first_document = (
        "\n\n".join(
            f"Section {index} common body words for this document."
            for index in range(400)
        )
        + "\n\nspecialtarget appears in the final section."
    )
    second_document = "\n\n".join(
        f"Section {index} otherdocument words without the requested term."
        for index in range(400)
    )

    excerpt, is_partial = login_server._build_document_context(
        first_document,
        "specialtarget",
    )
    other_excerpt, other_is_partial = login_server._build_document_context(
        second_document,
        "specialtarget",
    )

    assert is_partial
    assert len(excerpt) <= 6_000
    assert "specialtarget" in excerpt
    assert other_is_partial
    assert "specialtarget" not in other_excerpt


def test_upload_followup_and_reload_reuse_the_conversation_document(
    tmp_path,
    monkeypatch,
):
    profile_config = _write_model_profiles_config(
        tmp_path,
        {
            "Ornith-1.5-9B-Q4_K_M.gguf": {
                "context_budget_tokens": 16_000,
                "max_response_tokens": 4_096,
                "thinking_toggle": True,
            },
        },
    )
    monkeypatch.setattr(settings, "MODEL_PROFILE_CONFIG_PATH", profile_config)

    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)
        private_text = "Les clés de la Citadelle sont bleues."

        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "notes.md",
            private_text.encode(),
        ) as response:
            assert response.code == 201
            document = _json_response(response)
        assert document["status"] == "attached"

        with (
            patch.object(
                chat,
                "extract_model_name",
                return_value="Ornith-1.5-9B-Q4_K_M.gguf",
            ),
            patch.object(
                settings,
                "MODEL_PROFILE_CONFIG_PATH",
                profile_config,
            ),
            patch.object(
                login_server,
                "call_llamafile",
                return_value="Réponse modèle",
            ) as call_model,
        ):
            with api_post(
                opener,
                base_url,
                f"/api/sessions/{session_id}/messages",
                token,
                {"content": "Quelle est la couleur des clés ?", "stream": False},
            ) as response:
                assert response.code == 201
            first_prompt = call_model.call_args_list[0][0][0][-1]["content"]
            assert private_text in first_prompt
            assert call_model.call_args_list[0][1]["max_tokens"] == 4_096
            assert call_model.call_args_list[0][1]["has_document"] is True
            assert call_model.call_args_list[0][1]["chat_template_kwargs"] == {
                "enable_thinking": False
            }

            with open_no_redirect(
                opener,
                urllib.request.Request(
                    f"{base_url}/api/sessions/{session_id}/messages",
                    headers={"Cookie": f"{SESSION_COOKIE_NAME}={token}"},
                ),
            ) as response:
                reloaded_history = _json_response(response)
            assert reloaded_history["document"]["metadata"]["file_name"] == (
                "notes.md"
            )

            with api_post(
                opener,
                base_url,
                f"/api/sessions/{session_id}/messages",
                token,
                {"content": "Rappelle-moi la couleur.", "stream": False},
            ) as response:
                assert response.code == 201
            second_prompt = call_model.call_args_list[1][0][0][-1]["content"]
            assert private_text in second_prompt
            assert call_model.call_args_list[1][1]["has_document"] is True

        with open_no_redirect(
            opener,
            urllib.request.Request(
                f"{base_url}/api/sessions/{session_id}/messages",
                headers={"Cookie": f"{SESSION_COOKIE_NAME}={token}"},
            ),
        ) as response:
            history = _json_response(response)
        assert history["document"]["metadata"]["file_name"] == "notes.md"
        assert len(history["messages"]) == 4
        assert all(
            private_text not in message["content"]
            for message in history["messages"]
        )


def test_second_document_is_rejected_without_replacing_the_first():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)

        first = _upload(
            opener, base_url, token, session_id, "first.md", b"first"
        )
        first_data = _json_response(first)
        second = _upload(
            opener, base_url, token, session_id, "second.md", b"second"
        )

        assert second.code == 409
        second.close()
        with closing(sqlite3.connect(db_path)) as conn:
            row = conn.execute(
                "SELECT id, content FROM conversation_documents "
                "WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        assert row == (first_data["document_id"], "first")


def test_upload_enforces_format_classification_and_size_limits():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        credential = "alice"
        user_id = create_test_user(db_path, "alice", credential)
        cookie = login_as(opener, base_url, "alice", credential)
        session_id = _new_session(user_id, db_path)

        for filename in ("notes.csv", "notes.json", "notes.bin"):
            with _upload(
                opener, base_url, cookie, session_id, filename, b"plain"
            ) as response:
                assert response.code == 415

        for filename, content, expected_status in (
            ("empty.md", b"", 400),
            ("invalid.md", b"\xff", 400),
            ("critical.md", b"MZ executable marker", 403),
            ("oversized.md", b"x" * (256 * 1024 + 1), 413),
            ("too-many-chars.md", b"x" * 200_001, 413),
        ):
            with _upload(
                opener, base_url, cookie, session_id, filename, content
            ) as response:
                assert response.code == expected_status


@pytest.mark.parametrize(
    ("role", "platform", "expected"),
    (
        ("user", "win32", [".md", ".txt"]),
        ("admin", "win32", [".md", ".txt", ".sql"]),
        ("user", "linux", [".md"]),
        ("admin", "darwin", [".md"]),
    ),
)
def test_chat_upload_capabilities_are_role_and_platform_scoped(
    role,
    platform,
    expected,
):
    assert login_server.get_chat_upload_capabilities(role, platform) == expected


def test_posix_text_capabilities_require_explicit_enablement(monkeypatch):
    monkeypatch.setattr(chat, "POSIX_CHAT_TEXT_UPLOADS_ENABLED", False)
    assert login_server.get_chat_upload_capabilities("admin", "linux") == [".md"]
    assert login_server.get_chat_upload_capabilities("admin", "darwin") == [".md"]

    monkeypatch.setattr(chat, "POSIX_CHAT_TEXT_UPLOADS_ENABLED", True)
    assert login_server.get_chat_upload_capabilities(
        "user",
        "linux",
    ) == [".md", ".txt"]
    assert login_server.get_chat_upload_capabilities(
        "admin",
        "darwin",
    ) == [".md", ".txt", ".sql"]


def test_chat_upload_capabilities_api_is_authenticated_and_role_scoped(
    monkeypatch,
):
    monkeypatch.setattr(chat, "CHAT_UPLOAD_PLATFORM", "win32")
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)

        with _get_upload_capabilities(opener, base_url) as response:
            assert response.code == 401

        user_credential = "alice"
        admin_credential = "admin"
        create_test_user(db_path, "alice", user_credential)
        create_test_user(
            db_path,
            "admin",
            admin_credential,
            role="admin",
        )
        user_cookie = login_as(opener, base_url, "alice", user_credential)
        admin_cookie = login_as(opener, base_url, "admin", admin_credential)

        with _get_upload_capabilities(
            opener,
            base_url,
            user_cookie,
        ) as response:
            assert response.code == 200
            user_capabilities = _json_response(response)
        with _get_upload_capabilities(
            opener,
            base_url,
            admin_cookie,
        ) as response:
            assert response.code == 200
            admin_capabilities = _json_response(response)

        assert user_capabilities == {"extensions": [".md", ".txt"]}
        assert admin_capabilities == {
            "extensions": [".md", ".txt", ".sql"]
        }


def test_upload_refuses_extensions_disabled_for_simulated_platform(monkeypatch):
    monkeypatch.setattr(chat, "CHAT_UPLOAD_PLATFORM", "linux")
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        credential = "alice"
        user_id = create_test_user(db_path, "alice", credential)
        session_cookie = login_as(opener, base_url, "alice", credential)
        session_id = _new_session(user_id, db_path)

        with _upload(
            opener,
            base_url,
            session_cookie,
            session_id,
            "notes.md",
            b"markdown",
        ) as response:
            assert response.code == 201

        text_session_id = _new_session(user_id, db_path)
        with _upload(
            opener,
            base_url,
            session_cookie,
            text_session_id,
            "notes.txt",
            b"plain text",
        ) as response:
            assert response.code == 415


def test_structured_uploads_are_not_advertised_without_platform_proof():
    capabilities = login_server.get_chat_upload_capabilities("admin", "win32")

    assert ".csv" not in capabilities
    assert ".json" not in capabilities


def test_enabled_json_upload_is_parsed_in_worker_before_persistence(monkeypatch):
    monkeypatch.setattr(chat, "CHAT_UPLOAD_PLATFORM", "win32")
    monkeypatch.setattr(
        chat,
        "STRUCTURED_CHAT_UPLOAD_PLATFORMS",
        frozenset({"win32"}),
    )

    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)

        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "facts.json",
            b'{"colour":"blue"}',
        ) as response:
            assert response.code == 201
            upload_result = _json_response(response)

        document = citadelle_memory.get_conversation_document_for_user(
            user_id,
            session_id,
            db_path=db_path,
        )

    assert upload_result["metadata"]["format"] == "json"
    assert document is not None
    stored = json.loads(document["content"])
    assert stored["source"] == '{"colour":"blue"}'
    assert stored["document"]["format"] == "json"
    assert stored["document"]["segments"][0]["pointer"] == "/colour"


def test_structured_chat_retrieval_includes_matching_locator(monkeypatch):
    monkeypatch.setattr(chat, "CHAT_UPLOAD_PLATFORM", "win32")
    monkeypatch.setattr(
        chat,
        "STRUCTURED_CHAT_UPLOAD_PLATFORMS",
        frozenset({"win32"}),
    )
    source = json.dumps(
        {
            "special": {"value": "specialtarget"},
            **{f"noise_{index}": f"unrelated-{index}" for index in range(1000)},
        }
    )

    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)
        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "facts.json",
            source.encode("utf-8"),
        ) as response:
            assert response.code == 201

        with (
            patch.object(
                login_server,
                "call_llamafile",
                return_value="Found it.",
            ) as call_model,
            api_post(
                opener,
                base_url,
                f"/api/sessions/{session_id}/messages",
                token,
                {"content": "specialtarget", "stream": False},
            ) as response,
        ):
            assert response.code == 201

    prompt = call_model.call_args.args[0][-1]["content"]
    assert "JSON Pointer /special" in prompt
    assert "specialtarget" in prompt
    assert "unrelated-999" not in prompt
    assert "1/1001 segments consultés" in prompt


def test_structured_upload_timeout_returns_gateway_error_without_persisting(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(chat, "CHAT_UPLOAD_PLATFORM", "win32")
    monkeypatch.setattr(
        chat,
        "STRUCTURED_CHAT_UPLOAD_PLATFORMS",
        frozenset({"win32"}),
    )
    real_temporary_directory = chat.TemporaryDirectory
    created_directories = []

    def temporary_directory(*args, **kwargs):
        directory = real_temporary_directory(dir=tmp_path)
        created_directories.append(Path(directory.name))
        return directory

    monkeypatch.setattr(chat, "TemporaryDirectory", temporary_directory)

    def timeout_worker(*args, **kwargs):
        raise chat.StructuredWorkerTimeout("timeout")

    monkeypatch.setattr(chat, "run_structured_worker", timeout_worker)
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)

        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "facts.json",
            b'{"colour":"blue"}',
        ) as response:
            assert response.code == 504

        assert citadelle_memory.get_conversation_document_for_user(
            user_id,
            session_id,
            db_path=db_path,
        ) is None
    assert created_directories
    assert all(not directory.exists() for directory in created_directories)


def test_malformed_json_upload_returns_bad_request_without_persistence(monkeypatch):
    monkeypatch.setattr(chat, "CHAT_UPLOAD_PLATFORM", "win32")
    monkeypatch.setattr(
        chat,
        "STRUCTURED_CHAT_UPLOAD_PLATFORMS",
        frozenset({"win32"}),
    )

    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)

        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "facts.json",
            b'{"colour":}',
        ) as response:
            assert response.code == 400

        assert citadelle_memory.get_conversation_document_for_user(
            user_id,
            session_id,
            db_path=db_path,
        ) is None


def test_structured_upload_limit_returns_413_without_persistence(monkeypatch):
    monkeypatch.setattr(chat, "CHAT_UPLOAD_PLATFORM", "win32")
    monkeypatch.setattr(
        chat,
        "STRUCTURED_CHAT_UPLOAD_PLATFORMS",
        frozenset({"win32"}),
    )
    content = json.dumps("x" * 200_001).encode("utf-8")

    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)

        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "facts.json",
            content,
        ) as response:
            assert response.code == 413

        assert citadelle_memory.get_conversation_document_for_user(
            user_id,
            session_id,
            db_path=db_path,
        ) is None


def test_escaped_nul_json_rejection_cleans_temporary_file_and_does_not_persist(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(chat, "CHAT_UPLOAD_PLATFORM", "win32")
    monkeypatch.setattr(
        chat,
        "STRUCTURED_CHAT_UPLOAD_PLATFORMS",
        frozenset({"win32"}),
    )
    real_temporary_directory = chat.TemporaryDirectory
    created_directories = []

    def temporary_directory(*args, **kwargs):
        directory = real_temporary_directory(dir=tmp_path)
        created_directories.append(Path(directory.name))
        return directory

    monkeypatch.setattr(chat, "TemporaryDirectory", temporary_directory)
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)

        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "facts.json",
            b'{"value":"\\u0000"}',
        ) as response:
            assert response.code == 400

        assert citadelle_memory.get_conversation_document_for_user(
            user_id,
            session_id,
            db_path=db_path,
        ) is None

    assert created_directories
    assert all(not directory.exists() for directory in created_directories)


@pytest.mark.parametrize(
    ("filename", "username", "role"),
    (
        ("notes.md", "alice", "user"),
        ("notes.txt", "alice", "user"),
        ("notes.sql", "admin", "admin"),
    ),
)
def test_chat_text_formats_match_markdown_utf8_bom_and_control_rules(
    filename,
    username,
    role,
):
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        credential = username
        user_id = create_test_user(
            db_path,
            username,
            credential,
            role=role,
        )
        session_cookie = login_as(opener, base_url, username, credential)
        session_id = _new_session(user_id, db_path)

        with _upload(
            opener,
            base_url,
            session_cookie,
            session_id,
            filename,
            b"\xef\xbb\xbftext\x01",
        ) as response:
            assert response.code == 201
            data = _json_response(response)

        assert data["metadata"]["file_name"] == filename
        with closing(sqlite3.connect(db_path)) as conn:
            assert conn.execute(
                "SELECT content FROM conversation_documents WHERE session_id = ?",
                (session_id,),
            ).fetchone() == ("\ufefftext\x01",)

        for content in (b"", b"\xff", b"before\x00after"):
            error_session_id = _new_session(user_id, db_path)
            with _upload(
                opener,
                base_url,
                session_cookie,
                error_session_id,
                filename,
                content,
            ) as response:
                assert response.code == 400


def test_sql_upload_is_admin_only_and_stored_without_execution():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_credential = "alice"
        admin_credential = "admin"
        user_id = create_test_user(db_path, "alice", user_credential)
        admin_id = create_test_user(
            db_path,
            "admin",
            admin_credential,
            role="admin",
        )
        user_session = login_as(opener, base_url, "alice", user_credential)
        admin_session = login_as(opener, base_url, "admin", admin_credential)
        user_session_id = _new_session(user_id, db_path)
        admin_session_id = _new_session(admin_id, db_path)
        sql_text = "DROP TABLE users; -- texte uniquement"

        with _upload(
            opener,
            base_url,
            user_session,
            user_session_id,
            "notes.sql",
            sql_text.encode("utf-8"),
        ) as response:
            assert response.code == 403

        with _upload(
            opener,
            base_url,
            admin_session,
            admin_session_id,
            "notes.sql",
            sql_text.encode("utf-8"),
        ) as response:
            assert response.code == 201
            data = _json_response(response)

        assert data["metadata"]["classification"] == "sensitive"
        with closing(sqlite3.connect(db_path)) as conn:
            assert conn.execute(
                "SELECT content FROM conversation_documents WHERE session_id = ?",
                (admin_session_id,),
            ).fetchone() == (sql_text,)
            assert conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name = 'users'"
            ).fetchone() == ("users",)


def test_text_upload_limits_accept_exact_values_and_reject_one_more():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        credential = "alice"
        user_id = create_test_user(db_path, "alice", credential)
        session_cookie = login_as(opener, base_url, "alice", credential)
        max_bytes = extract_text.MAX_MARKDOWN_BYTES
        max_chars = extract_text.MAX_MARKDOWN_CHARS
        byte_exact = ("\U0001F642" * (max_bytes // 4)).encode("utf-8")
        char_exact = b"x" * max_chars

        for content, expected_status in (
            (byte_exact, 201),
            (byte_exact + b"x", 413),
            (char_exact, 201),
            (char_exact + b"x", 413),
        ):
            session_id = _new_session(user_id, db_path)
            with _upload(
                opener,
                base_url,
                session_cookie,
                session_id,
                "notes.txt",
                content,
            ) as response:
                assert response.code == expected_status
                if expected_status == 201:
                    _json_response(response)
                else:
                    response.close()


def test_text_upload_sanitizes_names_and_rejects_colons():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        credential = "alice"
        user_id = create_test_user(db_path, "alice", credential)
        session_cookie = login_as(opener, base_url, "alice", credential)
        session_id = _new_session(user_id, db_path)

        with _upload(
            opener,
            base_url,
            session_cookie,
            session_id,
            "../notes.txt",
            b"plain text",
        ) as response:
            assert response.code == 201
            data = _json_response(response)
        assert data["metadata"]["file_name"] == "notes.txt"

        invalid_session_id = _new_session(user_id, db_path)
        with _upload(
            opener,
            base_url,
            session_cookie,
            invalid_session_id,
            "bad:name.txt",
            b"plain text",
        ) as response:
            assert response.code == 400


def test_upload_requires_authentication_and_csrf():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)

        with _upload(
            opener,
            base_url,
            "",
            session_id,
            "notes.md",
            b"content",
        ) as response:
            assert response.code == 401
        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "notes.md",
            b"content",
            add_csrf=False,
        ) as response:
            assert response.code == 403


def test_admin_can_attach_sensitive_markdown_to_own_conversation():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        admin_id = create_test_user(db_path, "admin", "secret123", role="admin")
        admin_token = login_as(opener, base_url, "admin", "secret123")
        admin_session = _new_session(admin_id, db_path)

        with _upload(
            opener,
            base_url,
            admin_token,
            admin_session,
            ".env.private.md",
            b"private markdown text",
        ) as response:
            assert response.code == 201
            data = _json_response(response)

        assert data["metadata"]["classification"] == "sensitive"


def test_other_users_including_admin_cannot_upload_read_or_remove_document():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        alice_credential = "alice"
        bob_credential = "bob"
        admin_credential = "admin"
        alice_id = create_test_user(db_path, "alice", alice_credential)
        bob_id = create_test_user(db_path, "bob", bob_credential)
        admin_id = create_test_user(
            db_path,
            "admin",
            admin_credential,
            role="admin",
        )
        alice_cookie = login_as(opener, base_url, "alice", alice_credential)
        bob_cookie = login_as(opener, base_url, "bob", bob_credential)
        admin_cookie = login_as(opener, base_url, "admin", admin_credential)
        alice_session = _new_session(alice_id, db_path)
        _new_session(bob_id, db_path)
        _new_session(admin_id, db_path)

        with _upload(
            opener,
            base_url,
            alice_cookie,
            alice_session,
            "notes.md",
            b"private",
        ) as response:
            document_id = _json_response(response)["document_id"]

        for cookie in (bob_cookie, admin_cookie):
            with _upload(
                opener,
                base_url,
                cookie,
                alice_session,
                "other.md",
                b"other",
            ) as response:
                assert response.code == 404
            with _upload(
                opener,
                base_url,
                cookie,
                alice_session,
                "other.txt",
                b"other",
            ) as response:
                assert response.code == 404
            with _delete_document(
                opener,
                base_url,
                cookie,
                document_id,
            ) as response:
                assert response.code == 404
            with open_no_redirect(
                opener,
                urllib.request.Request(
                    f"{base_url}/api/sessions/{alice_session}/messages",
                    headers={"Cookie": f"{SESSION_COOKIE_NAME}={cookie}"},
                ),
            ) as response:
                assert response.code == 404

        with closing(sqlite3.connect(db_path)) as conn:
            assert conn.execute(
                "SELECT COUNT(*) FROM conversation_documents WHERE id = ?",
                (document_id,),
            ).fetchone() == (1,)


def test_removing_document_keeps_history_and_prevents_later_injection():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)
        private_text = "document secret bleu"
        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "notes.md",
            private_text.encode(),
        ) as response:
            document_id = _json_response(response)["document_id"]

        with patch.object(
            login_server,
            "call_llamafile",
            return_value="Réponse modèle",
        ) as call_model:
            with api_post(
                opener,
                base_url,
                f"/api/sessions/{session_id}/messages",
                token,
                {"content": "Question initiale", "stream": False},
            ) as response:
                assert response.code == 201
            first_prompt = call_model.call_args_list[0][0][0][-1]["content"]
            assert private_text in first_prompt
            assert call_model.call_args_list[0][1]["max_tokens"] == 2_048
            assert "chat_template_kwargs" not in call_model.call_args_list[0][1]

            with _delete_document(
                opener, base_url, token, document_id
            ) as response:
                assert response.code == 200

            with api_post(
                opener,
                base_url,
                f"/api/sessions/{session_id}/messages",
                token,
                {"content": "Question après retrait", "stream": False},
            ) as response:
                assert response.code == 201
            later_prompt = call_model.call_args_list[1][0][0][-1]["content"]
            assert private_text not in later_prompt
            assert "max_tokens" not in call_model.call_args_list[1][1]
            assert "has_document" not in call_model.call_args_list[1][1]
            assert "chat_template_kwargs" not in call_model.call_args_list[1][1]

        with open_no_redirect(
            opener,
            urllib.request.Request(
                f"{base_url}/api/sessions/{session_id}/messages",
                headers={"Cookie": f"{SESSION_COOKIE_NAME}={token}"},
            ),
        ) as response:
            history = _json_response(response)
        assert history["document"] is None
        assert len(history["messages"]) == 4


def test_document_profile_without_thinking_toggle_omits_template_kwargs(
    tmp_path,
    monkeypatch,
):
    profile_config = tmp_path / "llamafile_config.json"
    profile_config.write_text(
        json.dumps({
            "model_profiles": {
                "unsupported.gguf": {
                    "context_budget_tokens": 10_000,
                    "max_response_tokens": 3_000,
                    "thinking_toggle": False,
                },
            },
        }),
        encoding="utf-8",
    )
    monkeypatch.setattr(settings, "MODEL_PROFILE_CONFIG_PATH", profile_config)

    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)
        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "notes.md",
            b"document",
        ) as response:
            assert response.code == 201

        with (
            patch.object(
                login_server,
                "extract_model_name",
                return_value="unsupported.gguf",
            ),
            patch.object(
                login_server,
                "call_llamafile",
                return_value="Réponse modèle",
            ) as call_model,
            api_post(
                opener,
                base_url,
                f"/api/sessions/{session_id}/messages",
                token,
                {"content": "Question", "stream": False},
            ) as response,
        ):
            assert response.code == 201

    kwargs = call_model.call_args.kwargs
    assert kwargs["max_tokens"] == 3_000
    assert kwargs["has_document"] is True
    assert "chat_template_kwargs" not in kwargs


def test_document_profile_applies_to_streaming_requests(
    tmp_path,
    monkeypatch,
):
    profile_config = _write_model_profiles_config(
        tmp_path,
        {
            "Ornith-1.5-9B-Q4_K_M.gguf": {
                "context_budget_tokens": 16_000,
                "max_response_tokens": 4_096,
                "thinking_toggle": True,
            },
        },
    )
    monkeypatch.setattr(settings, "MODEL_PROFILE_CONFIG_PATH", profile_config)

    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _new_session(user_id, db_path)
        with _upload(
            opener,
            base_url,
            token,
            session_id,
            "notes.md",
            b"document",
        ) as response:
            assert response.code == 201

        with (
            patch.object(
                chat,
                "extract_model_name",
                return_value="Ornith-1.5-9B-Q4_K_M.gguf",
            ),
            patch.object(
                settings,
                "MODEL_PROFILE_CONFIG_PATH",
                profile_config,
            ),
            patch.object(
                login_server,
                "call_llamafile",
                return_value="Réponse modèle",
            ) as call_model,
            api_post(
                opener,
                base_url,
                f"/api/sessions/{session_id}/messages",
                token,
                {"content": "Question", "stream": True},
            ) as response,
        ):
            assert response.code == 200
            response.read()

    kwargs = call_model.call_args.kwargs
    assert kwargs["max_tokens"] == 4_096
    assert kwargs["has_document"] is True
    assert kwargs["chat_template_kwargs"] == {"enable_thinking": False}


def test_deleting_conversation_cascades_to_its_document():
    with api_test_context() as (_, _, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        user_id = create_test_user(db_path, "alice", "secret123")
        session_id = _new_session(user_id, db_path)
        document_id = citadelle_memory.add_conversation_document(
            user_id,
            session_id,
            "persisted text",
            {"file_name": "notes.md"},
            db_path=db_path,
        )

        citadelle_memory.delete_session(session_id, db_path=db_path)

        with closing(sqlite3.connect(db_path)) as conn:
            assert conn.execute(
                "SELECT COUNT(*) FROM conversation_documents WHERE id = ?",
                (document_id,),
            ).fetchone() == (0,)


def test_temporary_upload_files_are_removed_after_success_and_error(
    tmp_path,
    monkeypatch,
):
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        credential = "alice"
        user_id = create_test_user(db_path, "alice", credential)
        cookie = login_as(opener, base_url, "alice", credential)
        session_id = _new_session(user_id, db_path)
        real_temporary_directory = chat.TemporaryDirectory
        created_directories = []

        def temporary_directory(*args, **kwargs):
            directory = real_temporary_directory(dir=tmp_path)
            created_directories.append(Path(directory.name))
            return directory

        monkeypatch.setattr(
            chat,
            "TemporaryDirectory",
            temporary_directory,
        )

        with _upload(
            opener,
            base_url,
            cookie,
            session_id,
            "notes.md",
            b"valid text",
        ) as response:
            assert response.code == 201
        error_session_id = _new_session(user_id, db_path)
        with _upload(
            opener,
            base_url,
            cookie,
            error_session_id,
            "invalid.md",
            b"\xff",
        ) as response:
            assert response.code == 400
        text_error_session_id = _new_session(user_id, db_path)
        with _upload(
            opener,
            base_url,
            cookie,
            text_error_session_id,
            "invalid.txt",
            b"\xff",
        ) as response:
            assert response.code == 400

        assert created_directories
        assert all(not directory.exists() for directory in created_directories)


def test_chat_html_exposes_document_controls():
    with api_test_context() as (base_url, opener, db_path):
        citadelle_memory.migrate_to_v11(db_path)
        credential = "alice"
        user_id = create_test_user(db_path, "alice", credential)
        session_cookie = login_as(opener, base_url, "alice", credential)
        _new_session(user_id, db_path)
        with open_no_redirect(
            opener,
            urllib.request.Request(
                base_url + "/",
                headers={"Cookie": f"{SESSION_COOKIE_NAME}={session_cookie}"},
            ),
        ) as response:
            assert response.code == 200
            html = response.read().decode("utf-8")
    script = (Path(login_server.WEB_DIR) / "chat.js").read_text(encoding="utf-8")

    assert 'id="attach-chat-document"' in html
    assert 'id="chat-document-file"' in html
    assert 'id="chat-document-formats"' in html
    assert 'id="chat-document-name"' in html
    assert 'id="remove-chat-document"' in html
    assert "Joindre un fichier" in html
    assert "Formats disponibles : .md" in html
    assert "/api/chat/upload" in script
    assert "/api/chat/upload/capabilities" in script
    assert "chatDocumentFile.accept" in script
    assert "/api/chat/document/" in script


def test_chat_document_reminder_is_rendered_as_a_distinct_safe_bubble():
    web_dir = Path(login_server.WEB_DIR)
    script = (web_dir / "chat.js").read_text(encoding="utf-8")
    style = (web_dir / "style.css").read_text(encoding="utf-8")

    assert "function updateChatDocumentReminder()" in script
    assert "Basé sur le fichier joint :" in script
    assert "reminderLabel.textContent" in script
    assert "if (existingReminder) existingReminder.remove();" in script
    assert 'reminderButton.setAttribute(' in script
    assert '"aria-label"' in script
    assert 'addEventListener("click", removeChatDocument)' in script
    assert "lastAssistantMessage.after(reminder)" in script
    assert script.count("updateChatDocumentReminder();") >= 5
    assert ".chat-document-reminder" in style


def test_chat_upload_selection_rejects_unannounced_formats_before_upload():
    script = (Path(login_server.WEB_DIR) / "chat.js").read_text(
        encoding="utf-8"
    )
    handler_start = script.index("function handleChatDocumentFileSelection()")
    handler_end = script.index("\nasync function uploadChatDocument", handler_start)
    selection_handler = script[handler_start:handler_end]

    assert "await chatUploadCapabilitiesPromise" in selection_handler
    assert "chatUploadExtensions = new Set(extensions)" in script
    assert "chatUploadExtensions.has(extension)" in selection_handler
    rejection = selection_handler.split(
        "if (!chatUploadExtensions.has(extension))",
        maxsplit=1,
    )[1].split("\n\t}", maxsplit=1)[0]
    assert "Format non pris en charge." in rejection
    assert "return;" in rejection
    assert "uploadChatDocument" not in rejection
    assert rejection.index("return;") < selection_handler.index(
        "uploadChatDocument(file);"
    )

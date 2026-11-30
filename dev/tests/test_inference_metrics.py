"""Tests for inference metadata persistence and lifecycle."""

import io
import json
import sqlite3
import sys
import tempfile
import urllib.error
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import citadelle_memory
import login_server


def _prepare_db(db_path: Path) -> None:
    with patch.object(
        citadelle_memory,
        "migrate_to_v8",
        side_effect=lambda *args, **kwargs: None,
    ):
        citadelle_memory.init_db(db_path)
    with citadelle_memory._connect(db_path) as conn:
        table = conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name='inference_metrics'"
        ).fetchone()
    assert table is not None
    citadelle_memory.migrate_to_v5(db_path)
    citadelle_memory.migrate_to_v8(db_path)
    citadelle_memory.migrate_to_v8(db_path)
    with citadelle_memory._connect(db_path) as conn:
        columns = [
            row["name"]
            for row in conn.execute("PRAGMA table_info(inference_metrics)")
        ]
    assert columns.count("model_name") == 1


def _create_user(db_path: Path, username: str) -> int:
    with citadelle_memory._connect(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO users (username, created_at) VALUES (?, ?)",
            (username, citadelle_memory._utcnow()),
        )
        return cursor.lastrowid


def _create_session(db_path: Path, user_id: int) -> int:
    now = citadelle_memory._utcnow()
    with citadelle_memory._connect(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO sessions "
            "(user_id, created_at, updated_at) VALUES (?, ?, ?)",
            (user_id, now, now),
        )
        return cursor.lastrowid


def test_record_inference_is_scoped_to_user():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        alice_id = _create_user(db_path, "alice")
        bob_id = _create_user(db_path, "bob")
        alice_session = _create_session(db_path, alice_id)

        citadelle_memory.record_inference(
            alice_id,
            alice_session,
            duration_ms=37,
            status="ok",
            prompt_tokens=12,
            completion_tokens=4,
            db_path=db_path,
            model_name="Qwen3-4B-Q4_K_M.gguf",
        )
        citadelle_memory.record_inference(
            bob_id,
            None,
            duration_ms=9,
            status="error",
            prompt_tokens=None,
            completion_tokens=None,
            db_path=db_path,
        )

        with citadelle_memory._connect(db_path) as conn:
            alice_rows = conn.execute(
                "SELECT user_id, session_id, duration_ms, status, "
                "prompt_tokens, completion_tokens, model_name "
                "FROM inference_metrics WHERE user_id = ?",
                (alice_id,),
            ).fetchall()
            bob_rows = conn.execute(
                "SELECT user_id, session_id, duration_ms, status, model_name "
                "FROM inference_metrics WHERE user_id = ?",
                (bob_id,),
            ).fetchall()

        assert [tuple(row) for row in alice_rows] == [
            (alice_id, alice_session, 37, "ok", 12, 4, "Qwen3-4B-Q4_K_M.gguf")
        ]
        assert [tuple(row) for row in bob_rows] == [
            (bob_id, None, 9, "error", None)
        ]


def test_inference_cascade_on_user_delete():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        user_id = _create_user(db_path, "alice")
        session_id = _create_session(db_path, user_id)
        citadelle_memory.record_inference(
            user_id,
            session_id,
            duration_ms=20,
            status="ok",
            db_path=db_path,
        )

        with citadelle_memory._connect(db_path) as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            count = conn.execute(
                "SELECT COUNT(*) FROM inference_metrics"
            ).fetchone()[0]

        assert count == 0


def test_inference_session_delete_sets_session_null():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        user_id = _create_user(db_path, "alice")
        session_id = _create_session(db_path, user_id)
        citadelle_memory.record_inference(
            user_id,
            session_id,
            duration_ms=20,
            status="ok",
            db_path=db_path,
        )

        with citadelle_memory._connect(db_path) as conn:
            conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            row = conn.execute(
                "SELECT user_id, session_id FROM inference_metrics"
            ).fetchone()

        assert tuple(row) == (user_id, None)


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class _FakeSseResponse:
    def __init__(self, events: list[dict]) -> None:
        self.lines = [
            f"data: {json.dumps(event)}\n\n".encode()
            for event in events
        ]
        self.lines.append(b"data: [DONE]\n\n")
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def __iter__(self):
        yield from self.lines

    def close(self) -> None:
        self.closed = True


def _read_metric(db_path: Path):
    with citadelle_memory._connect(db_path) as conn:
        return conn.execute(
            "SELECT * FROM inference_metrics ORDER BY id DESC LIMIT 1"
        ).fetchone()


def _call_with_response(
    db_path: Path,
    response,
    *,
    stream: bool = False,
    on_chunk=None,
    **kwargs,
) -> str:
    with (
        patch.object(login_server, "MEMORY_DB_PATH", db_path),
        patch.object(citadelle_memory, "DB_PATH", db_path),
        patch.object(login_server, "extract_model_name", return_value="test.gguf"),
        patch.object(
            login_server.urllib.request,
            "urlopen",
            return_value=response,
        ),
    ):
        return login_server.call_llamafile(
            [{
                "role": "user",
                "content": (
                    "private-user-text private-document-text "
                    "private-password private-token"
                ),
            }],
            1,
            1,
            stream=stream,
            on_chunk=on_chunk,
            **kwargs,
        )


def test_call_llamafile_records_usage_without_content_and_is_best_effort():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        user_id = _create_user(db_path, "alice")
        session_id = _create_session(db_path, user_id)
        payload = {
            "choices": [
                {"message": {"content": "Réponse simulée"}},
            ],
            "usage": {"prompt_tokens": 12, "completion_tokens": 5},
        }
        messages = [{"role": "user", "content": "Demande simulée"}]

        with patch.object(login_server, "MEMORY_DB_PATH", db_path):
            with patch.object(
                login_server.urllib.request,
                "urlopen",
                return_value=_FakeResponse(payload),
            ):
                result = login_server.call_llamafile(
                    messages,
                    user_id,
                    session_id,
                )

            with citadelle_memory._connect(db_path) as conn:
                row = conn.execute(
                    "SELECT user_id, session_id, duration_ms, status, "
                    "prompt_tokens, completion_tokens, timestamp, model_name, "
                    "finish_reason, thinking, max_tokens, stream, "
                    "response_chars, interrupted, suspected_loop, "
                    "reasoning_chars, has_document, "
                    "error_category "
                    "FROM inference_metrics"
                ).fetchone()
                columns = {
                    item["name"]
                    for item in conn.execute(
                        "PRAGMA table_info(inference_metrics)"
                    )
                }

            assert result == "Réponse simulée"
            assert row["user_id"] == user_id
            assert row["session_id"] == session_id
            assert isinstance(row["duration_ms"], int)
            assert row["duration_ms"] >= 0
            assert row["status"] == "ok"
            assert row["prompt_tokens"] == 12
            assert row["completion_tokens"] == 5
            assert row["timestamp"]
            assert row["model_name"] == login_server.extract_model_name()
            assert row["finish_reason"] is None
            assert row["thinking"] is None
            assert row["max_tokens"] is None
            assert row["stream"] == 0
            assert row["response_chars"] == len("Réponse simulée")
            assert row["interrupted"] == 0
            assert row["suspected_loop"] == 0
            assert row["reasoning_chars"] == 0
            assert row["has_document"] == 0
            assert row["error_category"] is None
            assert "prompt" not in columns
            assert "response" not in columns

            with patch.object(
                login_server.urllib.request,
                "urlopen",
                side_effect=urllib.error.URLError(
                    TimeoutError("simulated timeout")
                ),
            ):
                try:
                    login_server.call_llamafile(
                        messages,
                        user_id,
                        session_id,
                    )
                except login_server.LoginError:
                    pass
                else:
                    raise AssertionError("Timeout should raise LoginError")

            with citadelle_memory._connect(db_path) as conn:
                timeout_row = conn.execute(
                    "SELECT status, prompt_tokens, completion_tokens "
                    "FROM inference_metrics WHERE status = 'timeout'"
                ).fetchone()
            assert tuple(timeout_row) == ("timeout", None, None)

            with patch.object(
                login_server.urllib.request,
                "urlopen",
                return_value=_FakeResponse(payload),
            ), patch.object(
                login_server,
                "record_inference",
                side_effect=sqlite3.OperationalError("unavailable"),
            ), redirect_stderr(io.StringIO()) as stderr:
                result = login_server.call_llamafile(
                    messages,
                    user_id,
                    session_id,
                )

            assert result == "Réponse simulée"
            assert "OperationalError" in stderr.getvalue()
            assert "Demande simulée" not in stderr.getvalue()
            assert "Réponse simulée" not in stderr.getvalue()


def test_inference_metrics_v14_migration_is_additive_and_idempotent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        with citadelle_memory._connect(db_path) as conn:
            conn.executescript(citadelle_memory.SCHEMA_SQL)
        citadelle_memory.migrate_to_v5(db_path)
        citadelle_memory.migrate_to_v8(db_path)
        user_id = _create_user(db_path, "second-user")
        session_id = _create_session(db_path, user_id)
        with citadelle_memory._connect(db_path) as conn:
            conn.execute(
                "INSERT INTO inference_metrics "
                "(user_id, session_id, timestamp, duration_ms, status, "
                "model_name) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    user_id,
                    session_id,
                    citadelle_memory._utcnow(),
                    17,
                    "ok",
                    "test.gguf",
                ),
            )

        with citadelle_memory._connect(db_path) as conn:
            before_columns = [
                tuple(row)
                for row in conn.execute(
                    "PRAGMA table_info(inference_metrics)"
                )
            ]
            before_row = tuple(
                conn.execute("SELECT * FROM inference_metrics").fetchone()
            )

        citadelle_memory.migrate_to_v14(db_path)
        with citadelle_memory._connect(db_path) as conn:
            after_first = [
                tuple(row)
                for row in conn.execute(
                    "PRAGMA table_info(inference_metrics)"
                )
            ]
        citadelle_memory.migrate_to_v14(db_path)

        with citadelle_memory._connect(db_path) as conn:
            after_second = [
                tuple(row)
                for row in conn.execute(
                    "PRAGMA table_info(inference_metrics)"
                )
            ]
            rows = conn.execute("SELECT * FROM inference_metrics").fetchall()

        new_columns = after_first[len(before_columns):]
        assert [row[1] for row in new_columns] == [
            "finish_reason",
            "thinking",
            "max_tokens",
            "stream",
            "response_chars",
            "interrupted",
            "suspected_loop",
            "error_category",
        ]
        assert all(row[3] == 0 and row[4] is None for row in new_columns)
        assert after_first == after_second
        assert len(rows) == 1
        assert tuple(rows[0][:len(before_row)]) == before_row
        assert all(rows[0][column[1]] is None for column in new_columns)


def test_inference_metrics_v15_migration_is_additive_and_idempotent():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        with citadelle_memory._connect(db_path) as conn:
            conn.executescript(citadelle_memory.SCHEMA_SQL)
        citadelle_memory.migrate_to_v5(db_path)
        citadelle_memory.migrate_to_v8(db_path)
        citadelle_memory.migrate_to_v14(db_path)
        user_id = _create_user(db_path, "alice")
        session_id = _create_session(db_path, user_id)
        with citadelle_memory._connect(db_path) as conn:
            conn.execute(
                "INSERT INTO inference_metrics "
                "(user_id, session_id, timestamp, duration_ms, status, "
                "model_name, finish_reason, stream, response_chars, "
                "interrupted, suspected_loop) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    user_id,
                    session_id,
                    citadelle_memory._utcnow(),
                    23,
                    "ok",
                    "test.gguf",
                    "stop",
                    1,
                    9,
                    0,
                    0,
                ),
            )

        with citadelle_memory._connect(db_path) as conn:
            before_columns = [
                tuple(row)
                for row in conn.execute(
                    "PRAGMA table_info(inference_metrics)"
                )
            ]
            before_rows = [
                tuple(row)
                for row in conn.execute(
                    "SELECT * FROM inference_metrics ORDER BY id"
                )
            ]

        citadelle_memory.migrate_to_v15(db_path)
        with citadelle_memory._connect(db_path) as conn:
            after_first = [
                tuple(row)
                for row in conn.execute(
                    "PRAGMA table_info(inference_metrics)"
                )
            ]
        citadelle_memory.migrate_to_v15(db_path)

        with citadelle_memory._connect(db_path) as conn:
            after_second = [
                tuple(row)
                for row in conn.execute(
                    "PRAGMA table_info(inference_metrics)"
                )
            ]
            rows = conn.execute(
                "SELECT * FROM inference_metrics ORDER BY id"
            ).fetchall()

        new_columns = after_first[len(before_columns):]
        assert [row[1] for row in new_columns] == [
            "reasoning_chars",
            "has_document",
        ]
        assert all(
            row[2] == "INTEGER" and row[3] == 0 and row[4] is None
            for row in new_columns
        )
        assert after_first == after_second
        assert [tuple(row[:len(before_columns)]) for row in rows] == before_rows
        assert all(row["reasoning_chars"] is None for row in rows)
        assert all(row["has_document"] is None for row in rows)


def test_call_llamafile_records_safe_request_metadata():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        _create_user(db_path, "alice")
        _create_session(db_path, 1)
        content = "Réponse de test"
        reasoning = "raisonnement privé"
        response = _FakeResponse({
            "choices": [{
                "message": {
                    "content": content,
                    "reasoning_content": reasoning,
                },
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 3, "completion_tokens": 4},
        })

        result = _call_with_response(
            db_path,
            response,
            max_tokens=64,
            chat_template_kwargs={"enable_thinking": False},
            has_document=True,
        )
        row = _read_metric(db_path)

        assert result == content
        assert row["model_name"] == "test.gguf"
        assert row["finish_reason"] == "stop"
        assert row["thinking"] == 0
        assert row["max_tokens"] == 64
        assert row["stream"] == 0
        assert row["response_chars"] == len(content)
        assert row["interrupted"] == 0
        assert row["suspected_loop"] == 0
        assert row["reasoning_chars"] == len(reasoning)
        assert row["has_document"] == 1
        assert row["error_category"] is None
        assert all(
            secret not in tuple(row)
            for secret in (
                "private-user-text",
                "private-document-text",
                "private-password",
                "private-token",
            )
        )
        assert content not in tuple(row)
        assert reasoning not in tuple(row)


def test_call_llamafile_records_only_the_suspected_loop_flag():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        _create_user(db_path, "alice")
        _create_session(db_path, 1)
        repeated = "0123456789abcdefghij" * 5
        response = _FakeResponse({
            "choices": [{
                "message": {"content": repeated},
                "finish_reason": "stop",
            }],
        })

        assert _call_with_response(db_path, response) == repeated
        row = _read_metric(db_path)

        assert row["suspected_loop"] == 1
        assert row["response_chars"] == len(repeated)
        assert repeated not in tuple(row)


def test_call_llamafile_records_stream_and_truncated_finish_reason():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        _create_user(db_path, "alice")
        _create_session(db_path, 1)
        raw_content = "Réponse partielle"
        response = _FakeSseResponse([
            {"choices": [{"delta": {"content": raw_content}}]},
            {"choices": [{"delta": {}, "finish_reason": "length"}]},
        ])

        result = _call_with_response(db_path, response, stream=True)
        row = _read_metric(db_path)

        assert result.startswith(raw_content)
        assert row["finish_reason"] == "length"
        assert row["stream"] == 1
        assert row["response_chars"] == len(raw_content)
        assert row["interrupted"] == 0
        assert row["suspected_loop"] == 0
        assert row["prompt_tokens"] is None
        assert row["completion_tokens"] is None
        assert row["reasoning_chars"] == 0
        assert row["has_document"] == 0


def test_stream_usage_only_event_records_tokens_without_exposing_usage():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        _create_user(db_path, "alice")
        _create_session(db_path, 1)
        visible_text = "Réponse affichée"
        reasoning = ("Pense", " local")
        chunks = []
        response = _FakeSseResponse([
            {"choices": [{"delta": {"reasoning_content": reasoning[0]}}]},
            {
                "choices": [{
                    "delta": {
                        "reasoning_content": reasoning[1],
                        "content": visible_text,
                    }
                }]
            },
            {"choices": [{"delta": {}, "finish_reason": "stop"}]},
            {
                "choices": [],
                "usage": {"prompt_tokens": 11, "completion_tokens": 7},
            },
        ])

        result = _call_with_response(
            db_path,
            response,
            stream=True,
            on_chunk=chunks.append,
        )
        row = _read_metric(db_path)
        with citadelle_memory._connect(db_path) as conn:
            assistant_messages = conn.execute(
                "SELECT content FROM messages "
                "WHERE session_id = 1 AND role = 'assistant'"
            ).fetchall()

        assert result == visible_text
        assert chunks == [visible_text]
        assert row["prompt_tokens"] == 11
        assert row["completion_tokens"] == 7
        assert row["reasoning_chars"] == sum(map(len, reasoning))
        assert row["has_document"] == 0
        assert [message["content"] for message in assistant_messages] == [
            visible_text
        ]
        assert "usage" not in result
        assert "11" not in visible_text and "7" not in visible_text
        assert all(part not in visible_text for part in reasoning)


def test_stream_invalid_usage_values_remain_null():
    invalid_usage = [
        {"prompt_tokens": -1, "completion_tokens": -2},
        {"prompt_tokens": True, "completion_tokens": False},
        {"prompt_tokens": "11", "completion_tokens": "7"},
    ]
    for usage in invalid_usage:
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            _prepare_db(db_path)
            _create_user(db_path, "alice")
            _create_session(db_path, 1)
            response = _FakeSseResponse([
                {"choices": [{"delta": {"content": "Réponse"}}]},
                {"choices": [], "usage": usage},
            ])

            assert _call_with_response(
                db_path,
                response,
                stream=True,
            ) == "Réponse"
            row = _read_metric(db_path)

            assert row["prompt_tokens"] is None
            assert row["completion_tokens"] is None
            assert row["reasoning_chars"] == 0
            assert row["has_document"] == 0


def test_call_llamafile_records_empty_budget_exhaustion_as_error():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        _create_user(db_path, "alice")
        _create_session(db_path, 1)
        response = _FakeResponse({
            "choices": [{
                "message": {"content": ""},
                "finish_reason": "length",
            }],
        })

        try:
            _call_with_response(db_path, response)
        except login_server.LoginError:
            pass
        else:
            raise AssertionError("Empty exhausted response should fail")
        row = _read_metric(db_path)

        assert row["status"] == "error"
        assert row["finish_reason"] == "length"
        assert row["response_chars"] == 0
        assert row["interrupted"] == 0


def test_call_llamafile_records_interruption_and_partial_length():
    with tempfile.TemporaryDirectory() as temp_dir:
        db_path = Path(temp_dir) / "test.db"
        _prepare_db(db_path)
        _create_user(db_path, "alice")
        _create_session(db_path, 1)
        response = _FakeSseResponse([
            {
                "choices": [{
                    "delta": {
                        "content": "Partiel",
                        "reasoning_content": "plan",
                    }
                }]
            },
            {
                "choices": [{
                    "delta": {
                        "content": " rejeté",
                        "reasoning_content": "abc",
                    },
                    "finish_reason": "stop",
                }]
            },
            {
                "choices": [],
                "usage": {"prompt_tokens": 11, "completion_tokens": 7},
            },
        ])

        def disconnect_on_second_chunk(chunk: str) -> None:
            if chunk == " rejeté":
                raise ConnectionResetError("client déconnecté")

        result = _call_with_response(
            db_path,
            response,
            stream=True,
            on_chunk=disconnect_on_second_chunk,
        )
        row = _read_metric(db_path)

        assert result == "Partiel\n\n[Interrompu]"
        assert row["interrupted"] == 1
        assert row["response_chars"] == len("Partiel")
        assert row["stream"] == 1
        assert row["prompt_tokens"] is None
        assert row["completion_tokens"] is None
        assert row["finish_reason"] is None
        assert row["reasoning_chars"] == len("planabc")
        assert row["has_document"] == 0
        assert "Partiel" not in tuple(row)
        with citadelle_memory._connect(db_path) as conn:
            assistant_message = conn.execute(
                "SELECT content FROM messages "
                "WHERE session_id = 1 AND role = 'assistant'"
            ).fetchone()
        assert assistant_message["content"] == "Partiel\n\n[Interrompu]"


def test_call_llamafile_records_short_upstream_error_categories():
    failures = [
        (
            urllib.error.URLError(TimeoutError("timeout detail")),
            "timeout",
            "timeout",
        ),
        (
            urllib.error.URLError(ConnectionRefusedError("private host")),
            "error",
            "connection",
        ),
        (
            urllib.error.HTTPError(
                "http://localhost",
                400,
                "private response",
                {},
                None,
            ),
            "error",
            "http",
        ),
    ]
    for failure, expected_status, expected_category in failures:
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test.db"
            _prepare_db(db_path)
            _create_user(db_path, "alice")
            _create_session(db_path, 1)
            try:
                with (
                    patch.object(login_server, "MEMORY_DB_PATH", db_path),
                    patch.object(
                        login_server,
                        "extract_model_name",
                        return_value="test.gguf",
                    ),
                    patch.object(
                        login_server.urllib.request,
                        "urlopen",
                        side_effect=failure,
                    ),
                ):
                    login_server.call_llamafile(
                        [{"role": "user", "content": "private-user-text"}],
                        1,
                        1,
                        stream=True,
                    )
            except login_server.LoginError:
                pass
            else:
                raise AssertionError("Upstream failure should raise LoginError")
            row = _read_metric(db_path)

            assert row["status"] == expected_status
            assert row["error_category"] == expected_category
            assert "private-user-text" not in tuple(row)
            assert "private host" not in tuple(row)
            assert "private response" not in tuple(row)


def test_suspected_loop_detection_is_pure_and_handles_empty_text():
    repeated = "0123456789abcdefghij" * 5

    assert login_server.has_suspected_loop(repeated)
    assert not login_server.has_suspected_loop(
        "Une phrase normale qui ne se répète pas."
    )
    assert not login_server.has_suspected_loop("")


def run_all():
    tests = [
        test_record_inference_is_scoped_to_user,
        test_inference_cascade_on_user_delete,
        test_inference_session_delete_sets_session_null,
        test_call_llamafile_records_usage_without_content_and_is_best_effort,
        test_inference_metrics_v14_migration_is_additive_and_idempotent,
        test_inference_metrics_v15_migration_is_additive_and_idempotent,
        test_call_llamafile_records_safe_request_metadata,
        test_call_llamafile_records_only_the_suspected_loop_flag,
        test_call_llamafile_records_stream_and_truncated_finish_reason,
        test_stream_usage_only_event_records_tokens_without_exposing_usage,
        test_stream_invalid_usage_values_remain_null,
        test_call_llamafile_records_empty_budget_exhaustion_as_error,
        test_call_llamafile_records_interruption_and_partial_length,
        test_call_llamafile_records_short_upstream_error_categories,
        test_suspected_loop_detection_is_pure_and_handles_empty_text,
    ]
    for test in tests:
        test()
        print(f"{test.__name__}: OK")
    print(f"ALL {len(tests)} TESTS PASSED")


if __name__ == "__main__":
    run_all()

"""Tests d'intégration pour POST /api/sessions/{id}/messages."""

import importlib
import json
import sqlite3
import sys
import urllib.request
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

citadelle_memory = importlib.import_module("citadelle_memory")
login_server = importlib.import_module("login_server")
chat = importlib.import_module("chat")
from _helpers import (
    SESSION_COOKIE_NAME,
    api_post,
    api_test_context,
    create_test_user,
    login_as,
    open_no_redirect,
)


def api_post_message(opener, base_url, token, session_id, body, *, ensure_ascii=True):
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Cookie"] = f"{SESSION_COOKIE_NAME}={token}"
    request = urllib.request.Request(
        f"{base_url}/api/sessions/{session_id}/messages",
        data=json.dumps(body, ensure_ascii=ensure_ascii).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    return open_no_redirect(opener, request)


def create_session(opener, base_url, token):
    with api_post(
        opener,
        base_url,
        "/api/sessions",
        token,
        {"title": "Test"},
    ) as response:
        return json.loads(response.read().decode("utf-8"))["session_id"]


def test_post_message_ok():
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = create_session(opener, base_url, token)
        with patch.object(
            login_server, "call_llamafile", return_value="Bonjour!"
        ) as call:
            response = api_post_message(
                opener,
                base_url,
                token,
                session_id,
                {"content": "Salut"},
            )
        with response:
            assert response.code == 201
            result = json.loads(response.read().decode("utf-8"))
        assert result["assistant_message"] == {
            "role": "assistant",
            "content": "Bonjour!",
        }
        sent_messages = call.call_args.args[0]
        assert sent_messages[0]["role"] == "system"
        assert "Tu es Nexxus" in sent_messages[0]["content"]
        assert "alice" in sent_messages[0]["content"]
        assert "Qwen3-4B-Q4_K_M.gguf" in sent_messages[0]["content"]
        assert f"Session : {session_id}" in sent_messages[0]["content"]
        assert sent_messages[-1] == {"role": "user", "content": "Salut"}

        user_id = login_server.SESSIONS[token]
        stored = citadelle_memory.get_messages_for_user(
            user_id,
            session_id,
            db_path=db_path,
        )
        assert [(message["role"], message["content"]) for message in stored] == [
            ("user", "Salut"),
            ("assistant", "Bonjour!"),
        ]


def test_post_message_with_search_web():
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = create_session(opener, base_url, token)
        resp = api_post(
            opener, base_url, "/settings/web-search", token, {"enabled": True}
        )
        with resp:
            assert resp.code == 200
        fake_results = [
            {
                "title": "DuckDuckGo",
                "url": "https://duckduckgo.com/python",
                "snippet": "Le langage Python est un langage de programmation.",
            }
        ]
        with (
            patch.object(
                login_server, "call_llamafile", return_value="Bonjour!"
            ) as call,
            patch.object(chat, "search_web", return_value=fake_results),
        ):
            response = api_post_message(
                opener,
                base_url,
                token,
                session_id,
                {"content": "/search Python"},
            )
        with response:
            assert response.code == 201
            result = json.loads(response.read().decode("utf-8"))
        assert result["assistant_message"] == {
            "role": "assistant",
            "content": "Bonjour!",
        }
        sent_messages = call.call_args.args[0]
        user_content = sent_messages[-1]["content"]
        assert "Résultats de recherche Web :" in user_content
        assert "DuckDuckGo" in user_content
        assert "Python est un langage de programmation" in user_content
        assert "Question : Python" in user_content

        user_id = login_server.SESSIONS[token]
        stored = citadelle_memory.get_messages_for_user(
            user_id,
            session_id,
            db_path=db_path,
        )
        assert stored[0]["content"] == "/search Python"


def test_post_message_with_search_web_disabled():
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = create_session(opener, base_url, token)
        with (
            patch.object(
                login_server, "call_llamafile", return_value="Bonjour!"
            ) as call,
            patch.object(chat, "search_web") as search_mock,
        ):
            response = api_post_message(
                opener,
                base_url,
                token,
                session_id,
                {"content": "/search Python"},
            )
        with response:
            assert response.code == 201
        search_mock.assert_not_called()
        sent_messages = call.call_args.args[0]
        assert sent_messages[-1] == {"role": "user", "content": "/search Python"}


def test_post_settings_web_search_toggle():
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        assert chat.get_web_search_enabled() is False
        resp = api_post(
            opener, base_url, "/settings/web-search", token, {"enabled": True}
        )
        with resp:
            assert resp.code == 200
            result = json.loads(resp.read().decode("utf-8"))
        assert result == {"saved": True, "web_search_enabled": True}
        assert chat.get_web_search_enabled() is True
        resp = api_post(
            opener, base_url, "/settings/web-search", token, {"enabled": False}
        )
        with resp:
            assert resp.code == 200
            result = json.loads(resp.read().decode("utf-8"))
        assert result == {"saved": True, "web_search_enabled": False}
        assert chat.get_web_search_enabled() is False


@pytest.mark.parametrize(
    ("body", "ensure_ascii", "status", "error"),
    [
        ({"content": "\u754c" * 3000}, False, 201, None),
        ({"content": "\U0001f600" * 4000}, True, 201, None),
        ({"content": "a" * 4001}, True, 400, "Contenu trop long (max 4000)"),
        ({"content": "Salut", "padding": "a" * 48512}, True, 400, "Requête invalide"),
    ],
    ids=["utf8-cjk", "escaped-emoji", "too-many-characters", "too-many-bytes"],
)
def test_post_message_limits(body, ensure_ascii, status, error):
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = create_session(opener, base_url, token)
        with patch.object(
            login_server, "call_llamafile", return_value="Bonjour!"
        ) as call:
            with api_post_message(
                opener, base_url, token, session_id, body, ensure_ascii=ensure_ascii
            ) as response:
                assert response.code == status
                result = json.load(response)

        if error is None:
            assert call.call_args.args[0][-1]["content"] == body["content"]
        else:
            assert result == {"error": error}
            call.assert_not_called()


def test_post_message_persistence_error_returns_json_error():
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = create_session(opener, base_url, token)
        with (
            patch.object(login_server, "call_llamafile", return_value="Bonjour!"),
            patch.object(
                citadelle_memory,
                "add_message_pair",
                side_effect=sqlite3.OperationalError("disk full"),
            ),
        ):
            response = api_post_message(
                opener,
                base_url,
                token,
                session_id,
                {"content": "Salut"},
            )

        with response:
            assert response.code == 500
            assert json.loads(response.read().decode("utf-8")) == {
                "error": "Impossible d'enregistrer la conversation"
            }


def test_post_message_no_auth():
    with api_test_context() as (base_url, opener, _):
        with patch.object(login_server, "call_llamafile") as call:
            response = api_post_message(
                opener,
                base_url,
                None,
                1,
                {"content": "Salut"},
            )
        with response:
            assert response.code == 401
        call.assert_not_called()


def test_post_message_other_user():
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        create_test_user(db_path, "bob", "secret123")
        alice_token = login_as(opener, base_url, "alice", "secret123")
        bob_token = login_as(opener, base_url, "bob", "secret123")
        session_id = create_session(opener, base_url, alice_token)
        with patch.object(login_server, "call_llamafile") as call:
            response = api_post_message(
                opener,
                base_url,
                bob_token,
                session_id,
                {"content": "Salut"},
            )
        with response:
            assert response.code == 404
        call.assert_not_called()


def test_post_message_empty_content():
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = create_session(opener, base_url, token)
        with patch.object(login_server, "call_llamafile") as call:
            response = api_post_message(
                opener,
                base_url,
                token,
                session_id,
                {"content": "   "},
            )
        with response:
            assert response.code == 400
        call.assert_not_called()


def test_post_message_llamafile_error():
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = create_session(opener, base_url, token)
        with patch.object(
            login_server,
            "call_llamafile",
            side_effect=login_server.LoginError("llamafile down"),
        ):
            response = api_post_message(
                opener,
                base_url,
                token,
                session_id,
                {"content": "Salut"},
            )
        with response:
            assert response.code == 502
            result = json.loads(response.read().decode("utf-8"))
        assert "llamafile down" in result["error"]
        assert (
            citadelle_memory.get_messages_for_user(
                login_server.SESSIONS[token],
                session_id,
                db_path=db_path,
            )
            == []
        )


def run_all():
    tests = [
        test_post_message_ok,
        test_post_message_persistence_error_returns_json_error,
        test_post_message_no_auth,
        test_post_message_other_user,
        test_post_message_empty_content,
        test_post_message_llamafile_error,
    ]
    passed = 0
    for test in tests:
        test()
        print(f"{test.__name__}: OK")
        passed += 1
    print(f"ALL {passed} TESTS PASSED")


if __name__ == "__main__":
    run_all()

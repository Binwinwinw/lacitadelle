import importlib
import io
import json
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
_helpers = importlib.import_module("_helpers")
SESSION_COOKIE_NAME = _helpers.SESSION_COOKIE_NAME
api_post = _helpers.api_post
api_test_context = _helpers.api_test_context
create_test_user = _helpers.create_test_user
login_as = _helpers.login_as


class _FakeSseResponse:
    def __init__(self, events):
        self.lines = [
            f"data: {json.dumps(event)}\n\n".encode()
            for event in events
        ]
        self.lines.append(b"data: [DONE]\n\n")
        self.iterated = 0
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    def __iter__(self):
        for line in self.lines:
            self.iterated += 1
            yield line

    def close(self):
        self.closed = True


def _call_stream(events, *, session_id=None, on_chunk=None):
    response = _FakeSseResponse(events)
    with (
        patch.object(chat.urllib.request, "urlopen", return_value=response) as urlopen,
        patch.object(login_server, "record_inference"),
    ):
        result = login_server.call_llamafile(
            [{"role": "user", "content": "Salut"}],
            user_id=1,
            session_id=session_id,
            stream=True,
            on_chunk=on_chunk,
        )
    return result, urlopen


def _call_json(response_data):
    response = io.BytesIO(json.dumps(response_data).encode("utf-8"))
    with (
        patch.object(
            chat.urllib.request,
            "urlopen",
            return_value=response,
        ) as urlopen,
        patch.object(login_server, "record_inference"),
    ):
        result = login_server.call_llamafile(
            [{"role": "user", "content": "Salut"}],
            user_id=1,
            session_id=None,
            stream=False,
        )
    return result, urlopen


def test_call_llamafile_sends_chat_template_kwargs():
    response = io.BytesIO(
        json.dumps({
            "choices": [{
                "message": {"content": "Bonjour"},
                "finish_reason": "stop",
            }],
        }).encode("utf-8")
    )
    with (
        patch.object(
            chat.urllib.request,
            "urlopen",
            return_value=response,
        ) as urlopen,
        patch.object(login_server, "record_inference"),
    ):
        login_server.call_llamafile(
            [{"role": "user", "content": "Salut"}],
            user_id=1,
            session_id=None,
            chat_template_kwargs={"enable_thinking": False},
        )

    payload = json.loads(urlopen.call_args.args[0].data)
    assert payload["chat_template_kwargs"] == {"enable_thinking": False}


def test_stream_requests_usage_but_nonstream_does_not():
    events = [
        {"choices": [{"delta": {"content": "Bonjour"}, "finish_reason": "stop"}]},
        {"choices": [], "usage": {"prompt_tokens": 2, "completion_tokens": 1}},
    ]
    result, stream_urlopen = _call_stream(events)
    stream_payload = json.loads(stream_urlopen.call_args.args[0].data)

    assert result == "Bonjour"
    assert stream_payload["stream_options"] == {"include_usage": True}

    _, json_urlopen = _call_json({
        "choices": [{
            "message": {"content": "Bonjour"},
            "finish_reason": "stop",
        }],
    })
    json_payload = json.loads(json_urlopen.call_args.args[0].data)
    assert "stream_options" not in json_payload


def test_stream_relays_content_only_and_ignores_reasoning():
    chunks = []
    events = [
        {"choices": [{"delta": {"reasoning_content": "secret"}}]},
        {"choices": [{"delta": {"role": "assistant", "content": None}}]},
        {
            "choices": [{
                "delta": {
                    "content": "Bonjour",
                    "reasoning_content": "not for the client",
                }
            }]
        },
        {"choices": [{"delta": {"content": " le monde"}}]},
        {"choices": [{"delta": {"content": "!"}, "finish_reason": "stop"}]},
    ]

    result, urlopen = _call_stream(events, on_chunk=chunks.append)

    assert chunks == ["Bonjour", " le monde", "!"]
    assert result == "Bonjour le monde!"
    payload = json.loads(urlopen.call_args.args[0].data)
    assert payload["stream"] is True
    assert "reasoning_content" not in "".join(chunks)


def test_stream_empty_length_reports_budget_exhaustion():
    events = [
        {"choices": [{"delta": {}, "finish_reason": "length"}]},
    ]

    with pytest.raises(
        login_server.LoginError,
        match="Le modèle a épuisé son budget avant de répondre",
    ):
        _call_stream(events)


def test_stream_length_marks_partial_response_as_truncated():
    chunks = []
    events = [
        {"choices": [{"delta": {"content": "Partielle"}}]},
        {"choices": [{"delta": {}, "finish_reason": "length"}]},
    ]

    result, _ = _call_stream(events, on_chunk=chunks.append)

    marker = "\n\n[Réponse tronquée : limite de génération atteinte.]"
    assert result == "Partielle" + marker
    assert chunks == ["Partielle", marker]


def test_stream_disconnect_closes_upstream_and_saves_partial_as_interrupted():
    response = _FakeSseResponse([
        {"choices": [{"delta": {"content": "Partiel"}}]},
        {"choices": [{"delta": {"content": " non reçu"}}]},
        {"choices": [{"delta": {"content": "ne doit pas être lu"}}]},
    ])
    sent_chunks = []

    def disconnect_on_second_chunk(chunk):
        if chunk == " non reçu":
            raise ConnectionResetError("client déconnecté")
        sent_chunks.append(chunk)

    with (
        patch.object(
            chat.urllib.request,
            "urlopen",
            return_value=response,
        ),
        patch.object(login_server, "record_inference"),
        patch.object(citadelle_memory, "add_message") as add_message,
    ):
        result = login_server.call_llamafile(
            [{"role": "user", "content": "Salut"}],
            user_id=1,
            session_id=42,
            stream=True,
            on_chunk=disconnect_on_second_chunk,
        )

    assert result == "Partiel\n\n[Interrompu]"
    assert sent_chunks == ["Partiel"]
    assert response.iterated == 2
    assert response.closed
    add_message.assert_called_once_with(
        42,
        "assistant",
        "Partiel\n\n[Interrompu]",
    )

    next_result, _ = _call_stream([
        {"choices": [{"delta": {"content": "Après arrêt"}}]},
    ])
    assert next_result == "Après arrêt"


def test_sse_writer_disconnect_is_reported_without_raising():
    class DisconnectedWriter:
        def write(self, _data):
            raise BrokenPipeError("client déconnecté")

        def flush(self):
            raise AssertionError("flush must not run after write fails")

    class Handler:
        wfile = DisconnectedWriter()

    assert login_server._send_sse_event(Handler(), {"delta": "Partiel"}) is False


def test_chat_stop_button_is_accessible_and_cancels_only_streaming_requests():
    script = (Path(login_server.WEB_DIR) / "chat.js").read_text(
        encoding="utf-8"
    )
    style = (Path(login_server.WEB_DIR) / "style.css").read_text(
        encoding="utf-8"
    )
    page = (Path(login_server.WEB_DIR) / "chat.html").read_text(
        encoding="utf-8"
    )

    assert '<button type="submit" id="send-btn" disabled>Envoyer</button>' in page
    assert 'sendBtn.textContent = isStopping ? "Stop" : "Envoyer";' in script
    assert 'sendBtn.setAttribute("aria-label", sendBtn.textContent);' in script
    assert "activeChatAbortController.abort();" in script
    assert 'event.key === "Escape"' in script
    assert 'error.name === "AbortError"' in script
    assert "sendBtn.disabled = !streamRequested;" in script
    assert "setSendButtonState(streamRequested);" in script
    assert ".chat-form button.stop" in style
    assert 'const CHAT_RESPONSE_INTERRUPTED_MARKER = "\\n\\n[Interrompu]";' in script


@pytest.mark.parametrize("content", ["", None])
def test_nonstream_empty_length_reports_budget_exhaustion(content):
    response_data = {
        "choices": [{
            "message": {"content": content},
            "finish_reason": "length",
        }],
    }

    with pytest.raises(
        login_server.LoginError,
        match="Le modèle a épuisé son budget avant de répondre",
    ):
        _call_json(response_data)


def test_nonstream_length_marks_partial_response_as_truncated():
    response_data = {
        "choices": [{
            "message": {"content": "Partielle"},
            "finish_reason": "length",
        }],
    }

    result, _ = _call_json(response_data)

    assert result == (
        "Partielle\n\n[Réponse tronquée : limite de génération atteinte.]"
    )


def test_chat_ui_preserves_budget_error_for_nonstream_responses():
    script = (Path(login_server.WEB_DIR) / "chat.js").read_text(
        encoding="utf-8"
    )

    assert "budgetExhaustedMessage" in script
    assert "errorData.error === wrappedBudgetExhaustedMessage" in script


def test_stream_accumulates_only_delta_content():
    events = [
        {"choices": [{"delta": {"reasoning_content": "hidden"}}]},
        {"choices": [{"delta": {"content": "un"}}]},
        {"choices": [{"delta": {"content": " deux"}}]},
        {"choices": [{"delta": {"content": " trois"}}]},
    ]

    result, _ = _call_stream(events)

    assert result == "un deux trois"
    assert "hidden" not in result


def test_stream_saves_complete_assistant_message_once_at_done():
    events = []
    response = _FakeSseResponse([
        {"choices": [{"delta": {"content": "Bonjour"}}]},
        {"choices": [{"delta": {"content": "!"}}]},
    ])

    def save_message(session_id, role, content):
        events.append(("saved", role, content))

    with (
        patch.object(
            chat.urllib.request,
            "urlopen",
            return_value=response,
        ),
        patch.object(login_server, "record_inference"),
        patch.object(login_server, "add_message", side_effect=save_message) as add_message,
    ):
        result = login_server.call_llamafile(
            [{"role": "user", "content": "Salut"}],
            user_id=1,
            session_id=42,
            stream=True,
            on_chunk=lambda chunk: events.append(("chunk", chunk)),
        )

    assert result == "Bonjour!"
    add_message.assert_called_once_with(42, "assistant", "Bonjour!")
    assert events == [
        ("chunk", "Bonjour"),
        ("chunk", "!"),
        ("saved", "assistant", "Bonjour!"),
    ]


def _create_session(opener, base_url, token):
    with api_post(
        opener,
        base_url,
        "/api/sessions",
        token,
        {"title": "Streaming test"},
    ) as response:
        assert response.code == 201
        return json.loads(response.read().decode("utf-8"))["session_id"]


def _post_message(opener, base_url, token, session_id, body):
    request = urllib.request.Request(
        f"{base_url}/api/sessions/{session_id}/messages",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Cookie": f"{SESSION_COOKIE_NAME}={token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    from _helpers import open_no_redirect

    return open_no_redirect(opener, request)


def test_stream_budget_error_is_forwarded_to_the_chat_client():
    message = "Le modèle a épuisé son budget avant de répondre."
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _create_session(opener, base_url, token)
        with patch.object(
            login_server,
            "call_llamafile",
            side_effect=login_server.LoginError(message),
        ):
            response = _post_message(
                opener,
                base_url,
                token,
                session_id,
                {"content": "Question", "stream": True},
            )
            with response:
                events = [
                    json.loads(line[6:])
                    for line in response.read().decode("utf-8").splitlines()
                    if line.startswith("data: ")
                ]

    assert {"error": message} in events


def test_post_stream_false_keeps_json_response():
    with api_test_context() as (base_url, opener, db_path):
        create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _create_session(opener, base_url, token)
        with patch.object(
            login_server,
            "call_llamafile",
            return_value="Réponse complète",
        ) as call:
            response = _post_message(
                opener,
                base_url,
                token,
                session_id,
                {"content": "Salut", "stream": False},
            )

        with response:
            assert response.code == 201
            assert response.headers["Content-Type"] == "application/json; charset=utf-8"
            body = json.loads(response.read().decode("utf-8"))
        assert body == {
            "assistant_message": {
                "role": "assistant",
                "content": "Réponse complète",
            }
        }
        assert "stream" not in call.call_args.kwargs


def test_post_stream_true_returns_sse_headers_and_delta():
    with api_test_context() as (base_url, opener, db_path):
        user_id = create_test_user(db_path, "alice", "secret123")
        token = login_as(opener, base_url, "alice", "secret123")
        session_id = _create_session(opener, base_url, token)

        def fake_stream(messages, user_id, session_id, *, stream, on_chunk):
            assert stream is True
            on_chunk("Bonjour")
            on_chunk("!")
            login_server.add_message(session_id, "assistant", "Bonjour!")
            return "Bonjour!"

        with patch.object(login_server, "call_llamafile", side_effect=fake_stream):
            response = _post_message(
                opener,
                base_url,
                token,
                session_id,
                {"content": "Salut", "stream": True},
            )
            with response:
                assert response.code == 200
                assert response.headers["Content-Type"] == (
                    "text/event-stream; charset=utf-8"
                )
                assert response.headers["Cache-Control"] == "no-cache"
                assert response.headers["X-Accel-Buffering"] == "no"
                body = response.read().decode("utf-8")

        assert 'data: {"status": "thinking"}' in body
        assert 'data: {"delta": "Bonjour"}' in body
        assert 'data: {"delta": "!"}' in body
        events = [
            json.loads(line[6:])
            for line in body.splitlines()
            if line.startswith("data: ")
        ]
        done_event = next(event for event in events if event.get("done") is True)
        assert done_event["content"] == "Bonjour!"
        assert isinstance(done_event["duration_ms"], int)
        assert done_event["duration_ms"] >= 0
        assert "reasoning_content" not in body
        stored = citadelle_memory.get_messages_for_user(
            user_id,
            session_id,
            db_path=db_path,
        )
        assert [(message["role"], message["content"]) for message in stored] == [
            ("user", "Salut"),
            ("assistant", "Bonjour!"),
        ]

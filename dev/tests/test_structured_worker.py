"""Contract tests for the isolated CSV/JSON worker (C3)."""

from __future__ import annotations

import base64
import json
import subprocess
import sys
import time
from unittest.mock import patch

import pytest

from dev.tools.nodes import structured_worker as worker


def test_json_document_round_trips_through_worker() -> None:
    result = worker.run_structured_worker("json", b'{"nom":"Citadelle"}')

    assert result["format"] == "json"
    assert result["segments"][0]["pointer"] == "/nom"
    assert result["sheet"]["keys"] == ["nom"]


def test_csv_document_round_trips_through_worker() -> None:
    result = worker.run_structured_worker("csv", b"id,valeur\n1,un\n")

    assert result["format"] == "csv"
    assert result["segments"][0]["content"].startswith("id,valeur")


def test_invalid_document_is_a_bounded_worker_rejection() -> None:
    with pytest.raises(worker.StructuredWorkerRejected):
        worker.run_structured_worker("json", b"{invalid")


def test_document_limit_is_returned_as_limit_rejection() -> None:
    content = json.dumps("x" * 200_001).encode("utf-8")

    with pytest.raises(worker.StructuredWorkerRejected) as error:
        worker.run_structured_worker("json", content)

    assert error.value.category == "limit"


def test_unsupported_format_is_rejected_before_spawning() -> None:
    with patch.object(worker.subprocess, "Popen") as popen:
        with pytest.raises(worker.StructuredWorkerProtocolError):
            worker.run_structured_worker("xml", b"<x/>")

    popen.assert_not_called()


def test_request_with_invalid_utf8_is_rejected() -> None:
    request = json.dumps(
        {
            "version": worker.PROTOCOL_VERSION,
            "format": "json",
            "content_b64": base64.b64encode(b"\xff").decode("ascii"),
        }
    ).encode("ascii")

    response = worker._handle_worker_request(request)

    assert response["ok"] is False
    assert response["category"] == "invalid_document"


def test_worker_timeout_covers_blocked_request_write_and_reaps_child() -> None:
    original_popen = subprocess.Popen
    processes = []

    def record_popen(*args, **kwargs):
        process = original_popen(*args, **kwargs)
        processes.append(process)
        return process

    # The child deliberately leaves stdin unread; a maximum-sized request fills
    # the OS pipe and proves the wall-clock deadline covers the write itself.
    with (
        patch.object(worker, "_worker_command", return_value=[
            sys.executable, "-c", "import time; time.sleep(10)"
        ]),
        patch.object(worker.subprocess, "Popen", side_effect=record_popen),
    ):
        started = time.monotonic()
        with pytest.raises(worker.StructuredWorkerTimeout):
            worker.run_structured_worker(
                "json",
                b" " * worker.MAX_INPUT_BYTES,
                timeout=0.2,
            )

    assert time.monotonic() - started < 2
    assert len(processes) == 1
    assert processes[0].poll() is not None


def test_worker_response_larger_than_limit_is_rejected_and_child_reaped() -> None:
    original_popen = subprocess.Popen
    processes = []

    def record_popen(*args, **kwargs):
        process = original_popen(*args, **kwargs)
        processes.append(process)
        return process

    command = [
        sys.executable,
        "-c",
        "import sys; sys.stdin.buffer.read(); "
        "sys.stdout.buffer.write(b'x' * 2000000)",
    ]
    with (
        patch.object(worker, "_worker_command", return_value=command),
        patch.object(worker.subprocess, "Popen", side_effect=record_popen),
    ):
        with pytest.raises(worker.StructuredWorkerProtocolError):
            worker.run_structured_worker("json", b"{}")

    assert len(processes) == 1
    assert processes[0].poll() is not None


def test_worker_deadline_covers_processing_and_child_exit() -> None:
    original_popen = subprocess.Popen
    processes = []

    def record_popen(*args, **kwargs):
        process = original_popen(*args, **kwargs)
        processes.append(process)
        return process

    command = [
        sys.executable,
        "-c",
        "import sys, time; sys.stdin.buffer.read(); time.sleep(10)",
    ]
    with (
        patch.object(worker, "_worker_command", return_value=command),
        patch.object(worker.subprocess, "Popen", side_effect=record_popen),
    ):
        started = time.monotonic()
        with pytest.raises(worker.StructuredWorkerTimeout):
            worker.run_structured_worker("json", b"{}", timeout=0.2)

    assert time.monotonic() - started < 2
    assert len(processes) == 1
    assert processes[0].poll() is not None

"""Bounded stdin/stdout protocol and subprocess client for structured parsing."""

from __future__ import annotations

import base64
import json
import math
import subprocess
import sys
import threading
import time
from contextlib import suppress
from dataclasses import asdict
from pathlib import Path
from typing import Any

PROTOCOL_VERSION = 1
MAX_INPUT_BYTES = 256 * 1024
MAX_REQUEST_BYTES = ((MAX_INPUT_BYTES + 2) // 3) * 4 + 256
MAX_RESPONSE_BYTES = 1024 * 1024
WORKER_TIMEOUT_SECONDS = 5.0


class StructuredWorkerError(RuntimeError):
    """Base error for worker protocol, availability, and execution failures."""


class StructuredWorkerProtocolError(StructuredWorkerError):
    """The worker request or response violated the bounded protocol."""


class StructuredWorkerRejected(StructuredWorkerError):
    """The worker rejected a document without returning a partial result."""

    def __init__(self, message: str, category: str = "invalid_document") -> None:
        super().__init__(message)
        self.category = category


class StructuredWorkerTimeout(StructuredWorkerError, TimeoutError):
    """The full send/parse/response/exit operation exceeded its deadline."""


def _worker_command() -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--citadelle-structured-worker"]
    return [sys.executable, str(Path(__file__).resolve())]


def _stop_worker(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is None:
        with suppress(OSError):
            process.kill()
    try:
        process.wait(timeout=1)
    except subprocess.TimeoutExpired:
        with suppress(OSError):
            process.kill()
        process.wait()


def _run_bounded_process(
    command: list[str],
    request: bytes,
    timeout: float,
) -> bytes:
    """Exchange bounded bytes with a child under one wall-clock deadline."""
    if len(request) > MAX_REQUEST_BYTES:
        raise StructuredWorkerProtocolError("Worker request exceeds its limit.")
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be a positive finite number")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a positive finite number")

    deadline = time.monotonic() + timeout
    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
    except OSError as exc:
        raise StructuredWorkerError("Structured worker could not start.") from exc

    if process.stdin is None or process.stdout is None:
        _stop_worker(process)
        raise StructuredWorkerError("Worker pipes could not be opened.")
    output = bytearray()
    writer_error: list[BaseException] = []
    reader_error: list[BaseException] = []
    writer_done = threading.Event()
    reader_done = threading.Event()
    response_too_large = threading.Event()

    def write_request() -> None:
        try:
            view = memoryview(request)
            offset = 0
            while offset < len(view):
                written = process.stdin.write(view[offset:])
                if not written:
                    raise BrokenPipeError("worker closed request pipe")
                offset += written
        except Exception as exc:
            writer_error.append(exc)
        finally:
            with suppress(OSError):
                process.stdin.close()
            writer_done.set()

    def read_response() -> None:
        try:
            while len(output) <= MAX_RESPONSE_BYTES:
                remaining = MAX_RESPONSE_BYTES + 1 - len(output)
                chunk = process.stdout.read(min(64 * 1024, remaining))
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > MAX_RESPONSE_BYTES:
                    response_too_large.set()
                    break
        except Exception as exc:
            reader_error.append(exc)
        finally:
            reader_done.set()

    writer = threading.Thread(target=write_request, daemon=True)
    reader = threading.Thread(target=read_response, daemon=True)
    writer.start()
    reader.start()

    try:
        while not (writer_done.is_set() and reader_done.is_set()):
            if response_too_large.is_set():
                raise StructuredWorkerProtocolError(
                    "Worker response exceeds its limit."
                )
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise StructuredWorkerTimeout(
                    f"Structured worker exceeded its {timeout:g} second deadline."
                )
            try:
                process.wait(timeout=min(0.02, remaining))
            except subprocess.TimeoutExpired:
                continue
        if response_too_large.is_set():
            raise StructuredWorkerProtocolError("Worker response exceeds its limit.")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise StructuredWorkerTimeout(
                f"Structured worker exceeded its {timeout:g} second deadline."
            )
        try:
            return_code = process.wait(timeout=remaining)
        except subprocess.TimeoutExpired as exc:
            raise StructuredWorkerTimeout(
                f"Structured worker exceeded its {timeout:g} second deadline."
            ) from exc
    except (StructuredWorkerProtocolError, StructuredWorkerTimeout):
        _stop_worker(process)
        writer.join(timeout=1)
        reader.join(timeout=1)
        raise
    finally:
        with suppress(OSError):
            process.stdin.close()
        with suppress(OSError):
            process.stdout.close()

    if writer_error:
        raise StructuredWorkerProtocolError(
            "Worker did not receive the full request."
        ) from writer_error[0]
    if reader_error:
        raise StructuredWorkerProtocolError(
            "Worker response could not be read."
        ) from reader_error[0]
    if len(output) > MAX_RESPONSE_BYTES:
        raise StructuredWorkerProtocolError("Worker response exceeds its limit.")
    if return_code != 0:
        raise StructuredWorkerError("Structured worker exited unsuccessfully.")
    return bytes(output)


def _valid_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _validate_document(document: Any) -> dict[str, Any]:
    keys = {
        "format", "size_bytes", "lines", "columns", "is_partial", "segments",
        "sheet", "total_tokens", "total_segments",
    }
    if not isinstance(document, dict) or set(document) != keys:
        raise StructuredWorkerProtocolError("Worker returned an invalid document.")
    if (
        not isinstance(document["format"], str)
        or document["format"] not in {"csv", "json"}
    ):
        raise StructuredWorkerProtocolError("Worker returned an invalid format.")
    for key in ("size_bytes", "lines", "columns", "total_tokens", "total_segments"):
        if not _valid_int(document[key]):
            raise StructuredWorkerProtocolError(
                "Worker returned invalid document counts."
            )
    if not isinstance(document["is_partial"], bool):
        raise StructuredWorkerProtocolError("Worker returned an invalid partial flag.")
    if not isinstance(document["sheet"], dict) or not isinstance(
        document["segments"], list
    ):
        raise StructuredWorkerProtocolError(
            "Worker returned invalid sheet or segments."
        )
    if document["total_segments"] != len(document["segments"]):
        raise StructuredWorkerProtocolError(
            "Worker returned an inconsistent segment count."
        )
    segment_keys = {"pointer", "content", "tokens", "line_start", "line_end"}
    for segment in document["segments"]:
        if not isinstance(segment, dict) or set(segment) != segment_keys:
            raise StructuredWorkerProtocolError("Worker returned an invalid segment.")
        if not isinstance(segment["pointer"], str) or not isinstance(
            segment["content"], str
        ):
            raise StructuredWorkerProtocolError("Worker returned an invalid locator.")
        if not _valid_int(segment["tokens"]):
            raise StructuredWorkerProtocolError(
                "Worker returned invalid segment tokens."
            )
        for key in ("line_start", "line_end"):
            if segment[key] is not None and not _valid_int(segment[key]):
                raise StructuredWorkerProtocolError(
                    "Worker returned an invalid line locator."
                )
    return document


def run_structured_worker(
    file_format: str,
    content: bytes,
    *,
    timeout: float = WORKER_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Parse one CSV/JSON upload in a child process and return a checked result."""
    if not isinstance(file_format, str) or file_format not in {"csv", "json"}:
        raise StructuredWorkerProtocolError("Unsupported structured document format.")
    if not isinstance(content, bytes):
        raise TypeError("content must be bytes")
    if len(content) > MAX_INPUT_BYTES:
        raise StructuredWorkerRejected(
            "File exceeds the 256 KiB upload limit.", "limit"
        )
    request = json.dumps(
        {
            "version": PROTOCOL_VERSION,
            "format": file_format,
            "content_b64": base64.b64encode(content).decode("ascii"),
        },
        separators=(",", ":"),
    ).encode("ascii")
    response_bytes = _run_bounded_process(_worker_command(), request, timeout)
    try:
        response = json.loads(response_bytes)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise StructuredWorkerProtocolError("Worker returned invalid JSON.") from exc
    if (
        not isinstance(response, dict)
        or type(response.get("version")) is not int
        or response["version"] != PROTOCOL_VERSION
    ):
        raise StructuredWorkerProtocolError("Worker protocol version mismatch.")
    if response.get("ok") is False:
        if set(response) != {"version", "ok", "category", "error"}:
            raise StructuredWorkerProtocolError(
                "Worker returned an invalid error envelope."
            )
        category = response.get("category")
        message = response.get("error")
        if category not in {"invalid_document", "limit", "worker_error"}:
            raise StructuredWorkerProtocolError("Worker returned an invalid error.")
        if not isinstance(message, str) or len(message) > 1024:
            raise StructuredWorkerProtocolError(
                "Worker returned an invalid error message."
            )
        if category == "worker_error":
            raise StructuredWorkerError(message)
        raise StructuredWorkerRejected(message, category)
    if response.get("ok") is not True or set(response) != {"version", "ok", "document"}:
        raise StructuredWorkerProtocolError(
            "Worker returned an invalid response envelope."
        )
    return _validate_document(response["document"])


def _handle_worker_request(request: bytes) -> dict[str, Any]:
    if len(request) > MAX_REQUEST_BYTES:
        return {
            "version": PROTOCOL_VERSION,
            "ok": False,
            "category": "limit",
            "error": "Worker request exceeds its limit.",
        }
    try:
        payload = json.loads(request.decode("utf-8"))
        if (
            not isinstance(payload, dict)
            or set(payload) != {"version", "format", "content_b64"}
            or type(payload["version"]) is not int
            or payload["version"] != PROTOCOL_VERSION
            or not isinstance(payload["format"], str)
            or payload["format"] not in {"csv", "json"}
            or not isinstance(payload["content_b64"], str)
        ):
            raise ValueError("invalid request envelope")
        content_bytes = base64.b64decode(payload["content_b64"], validate=True)
        if len(content_bytes) > MAX_INPUT_BYTES:
            return {
                "version": PROTOCOL_VERSION,
                "ok": False,
                "category": "limit",
                "error": "File exceeds the 256 KiB upload limit.",
            }
        content = content_bytes.decode("utf-8", errors="strict")
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
        return {
            "version": PROTOCOL_VERSION,
            "ok": False,
            "category": "invalid_document",
            "error": f"Invalid worker request: {type(exc).__name__}.",
        }

    try:
        try:
            from .extract_structured import (
                StructuredError,
                StructuredLimitError,
                extract_csv_structured,
                extract_json_structured,
            )
        except ImportError:
            from extract_structured import (
                StructuredError,
                StructuredLimitError,
                extract_csv_structured,
                extract_json_structured,
            )
        parser = (
            extract_csv_structured
            if payload["format"] == "csv"
            else extract_json_structured
        )
        document = parser(content)
    except StructuredLimitError as exc:
        return {
            "version": PROTOCOL_VERSION,
            "ok": False,
            "category": "limit",
            "error": str(exc)[:1024],
        }
    except StructuredError as exc:
        return {
            "version": PROTOCOL_VERSION,
            "ok": False,
            "category": "invalid_document",
            "error": str(exc)[:1024],
        }

    return {
        "version": PROTOCOL_VERSION,
        "ok": True,
        "document": asdict(document),
    }


def main() -> int:
    """Read one bounded request from stdin and write one bounded JSON response."""
    request = sys.stdin.buffer.read(MAX_REQUEST_BYTES + 1)
    response = _handle_worker_request(request)
    response_bytes = json.dumps(
        response,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    if len(response_bytes) > MAX_RESPONSE_BYTES:
        response_bytes = json.dumps(
            {
                "version": PROTOCOL_VERSION,
                "ok": False,
                "category": "limit",
                "error": "Worker response exceeds its limit.",
            },
            separators=(",", ":"),
        ).encode("ascii")
    sys.stdout.buffer.write(response_bytes + b"\n")
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

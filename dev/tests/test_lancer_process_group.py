import os
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import lancer


def test_stops_ready_runtime_on_linux():
    runtime = object()
    with patch.object(lancer.platform, "system", return_value="Linux"):
        with patch.object(lancer, "_stop_process") as stop_process:
            lancer._stop_runtime_if_needed(runtime, app_ready=True)

    stop_process.assert_called_once_with(runtime)


def test_stops_ready_runtime_on_macos():
    runtime = object()
    with patch.object(lancer.platform, "system", return_value="Darwin"):
        with patch.object(lancer, "_stop_process") as stop_process:
            lancer._stop_runtime_if_needed(runtime, app_ready=True)

    stop_process.assert_called_once_with(runtime)


def test_keeps_ready_runtime_on_windows():
    runtime = object()
    with patch.object(lancer.platform, "system", return_value="Windows"):
        with patch.object(lancer, "_stop_process") as stop_process:
            lancer._stop_runtime_if_needed(runtime, app_ready=True)

    stop_process.assert_not_called()


def test_stops_unready_runtime_on_windows():
    runtime = object()
    with patch.object(lancer.platform, "system", return_value="Windows"):
        with patch.object(lancer, "_stop_process") as stop_process:
            lancer._stop_runtime_if_needed(runtime, app_ready=False)

    stop_process.assert_called_once_with(runtime)


def test_stops_unix_runtime_process_group_after_parent_exit(tmp_path):
    if os.name == "nt":
        pytest.skip("Les groupes de processus Unix ne sont pas disponibles")

    marker = tmp_path / "child-stopped"
    started = tmp_path / "child-started"
    child_script = tmp_path / "child.py"
    child_script.write_text(
        "import signal, time\n"
        f"marker = {str(marker)!r}\n"
        "def stop(*_):\n"
        "    open(marker, 'w').close()\n"
        "    raise SystemExit\n"
        "signal.signal(signal.SIGTERM, stop)\n"
        f"open({str(started)!r}, 'w').close()\n"
        "time.sleep(30)\n",
        encoding="utf-8",
    )
    runtime = tmp_path / "runtime"
    runtime.write_text(
        "#!" + sys.executable + "\n"
        "import subprocess, time\n"
        f"subprocess.Popen([{sys.executable!r}, {str(child_script)!r}])\n"
        "time.sleep(0.1)\n",
        encoding="utf-8",
    )
    runtime.chmod(0o755)

    process = lancer.start_llamafile(
        runtime,
        tmp_path / "model.gguf",
        "127.0.0.1",
        18080,
    )
    try:
        for _ in range(100):
            if started.exists() and process.poll() is not None:
                break
            time.sleep(0.02)
        assert started.exists()
        assert process.poll() is not None
        lancer._stop_process(process)
        for _ in range(100):
            if marker.exists():
                break
            time.sleep(0.02)
        assert marker.exists()
    finally:
        lancer._stop_process(process)

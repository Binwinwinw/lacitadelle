import json
import shlex
import socket
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "dev" / "tools"))

import bootstrap
import citadelle_memory
import creer_archive
import install
import lancer
import model_health


def test_lancer_detects_windows():
    with patch("lancer.platform.system", return_value="Windows"):
        assert lancer.get_runtime_binary() == (PROJECT_ROOT / "dist" / "llamafile.exe")


def test_lancer_detects_linux():
    with patch("lancer.platform.system", return_value="Linux"):
        assert lancer.get_runtime_binary() == (
            PROJECT_ROOT / "dist" / "llamafile-linux"
        )


def test_lancer_detects_macos():
    with patch("lancer.platform.system", return_value="Darwin"):
        assert lancer.get_runtime_binary() == (
            PROJECT_ROOT / "dist" / "llamafile-macos"
        )


def test_lancer_unsupported_os():
    with patch("lancer.platform.system", return_value="FreeBSD"):
        with pytest.raises(RuntimeError, match="FreeBSD"):
            lancer.get_runtime_binary()


def test_install_selects_linux_and_windows_destinations(tmp_path, monkeypatch):
    downloaded = []
    chmod_paths = []
    launched = []

    def fake_download(url, destination):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(url.encode("utf-8"))
        downloaded.append((url, destination))

    def record_launch(command, *, cwd, check):
        launched.append((command, cwd, check))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(bootstrap, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(bootstrap, "download", fake_download)
    monkeypatch.setattr(bootstrap, "verify_sha256", lambda *_: None)
    monkeypatch.setattr(
        bootstrap,
        "_make_executable",
        lambda path: chmod_paths.append(path),
    )
    monkeypatch.setattr(install.subprocess, "run", record_launch)
    with patch("install.platform.system", side_effect=["Linux", "Windows"]):
        assert install.main() == 0
        linux_runtime = tmp_path / "dist" / "llamafile-linux"
        assert linux_runtime.is_file()
        assert len(chmod_paths) == 1
        assert chmod_paths[0].parent == linux_runtime.parent
        assert chmod_paths[0].name.startswith(".tmp-llamafile-0.10.6-thin-")
        assert install.main() == 0

    runtime_url = (
        "https://github.com/mozilla-ai/llamafile/releases/download/"
        "0.10.6/llamafile-0.10.6-thin"
    )
    windows_runtime = tmp_path / "dist" / "llamafile.exe"
    assert windows_runtime.is_file()
    assert windows_runtime not in chmod_paths
    runtime_downloads = [item for item in downloaded if item[0] == runtime_url]
    assert [item[1].parent for item in runtime_downloads] == [
        tmp_path / "dist",
        tmp_path / "dist",
    ]
    assert len(runtime_downloads) == 2
    assert len(launched) == 2


def test_install_rejects_invalid_sha256(tmp_path):
    asset = tmp_path / "asset"
    asset.write_bytes(b"runtime")
    with pytest.raises(bootstrap.BootstrapError, match="Checksum invalide"):
        bootstrap.verify_sha256(asset, "0" * 64)


def test_config_has_universal_runtime():
    config = json.loads(
        (PROJECT_ROOT / "dev" / "tools" / "llamafile_config.json").read_text(
            encoding="utf-8"
        )
    )
    runtime = config["assets"]["runtime-universal"]
    assert runtime["url"].endswith("/llamafile-0.10.6-thin")
    assert runtime["sha256"] == (
        "756bf97febae557084e8ced9bde7a1cb0c7f6ce778530d582afa219406237a50"
    )
    assert runtime["destination_by_os"] == {
        "Windows": "dist/llamafile.exe",
        "Linux": "dist/llamafile-linux",
        "Darwin": "dist/llamafile-macos",
    }


def test_archive_includes_wrappers_and_executable_permissions(tmp_path, monkeypatch):
    archive_path = tmp_path / "lacitadelle-distribution.zip"
    monkeypatch.setattr(creer_archive, "ARCHIVE_PATH", archive_path)

    assert creer_archive.main() == 0
    with zipfile.ZipFile(archive_path) as archive:
        names = set(archive.namelist())
        assert set(creer_archive.ROOT_WRAPPERS) <= names
        assert "dev/tools/lancer.py" in names
        assert "dev/tools/install.py" in names
        assert "dev/tools/nodes/structured_worker.py" in names
        assert "dev/tools/nodes/extract_structured.py" in names
        assert not any(
            name.endswith((".gguf", ".exe"))
            or name in {"dist/llamafile-linux", "dist/llamafile-macos"}
            for name in names
        )
        for name in ("lancer.sh", "lancer.command", "install.sh", "install.command"):
            mode = archive.getinfo(name).external_attr >> 16 & 0o777
            assert mode == 0o755


def test_archive_normalizes_shell_wrapper_line_endings(tmp_path, monkeypatch):
    wrapper_names = (
        "install.sh",
        "lancer.sh",
        "install.command",
        "lancer.command",
    )
    for name in creer_archive.ROOT_WRAPPERS:
        content = (
            b"#!/usr/bin/env bash\r\necho ready\r\n"
            if name in wrapper_names
            else b"@echo off\r\necho ready\r\n"
        )
        (tmp_path / name).write_bytes(content)

    archive_path = tmp_path / "distribution.zip"
    monkeypatch.setattr(creer_archive, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(creer_archive, "ARCHIVE_PATH", archive_path)

    assert creer_archive.main() == 0
    with zipfile.ZipFile(archive_path) as archive:
        for name in wrapper_names:
            content = archive.read(name)
            assert b"\r\n" not in content
            assert b"\n" in content
            assert content.startswith(b"#!/usr/bin/env bash\n")
            mode = archive.getinfo(name).external_attr >> 16 & 0o777
            assert mode == 0o755


def test_runtime_port_check_rejects_occupied_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        with pytest.raises(lancer.LauncherError, match="déjà utilisé"):
            lancer._ensure_runtime_port_available("127.0.0.1", port)


def test_cascade_does_not_start_runtime_when_port_is_occupied(
    tmp_path,
    monkeypatch,
):
    def refuse_port(*_args):
        raise lancer.LauncherError("port occupé")

    start_runtime = MagicMock()
    monkeypatch.setattr(lancer, "_ensure_runtime_port_available", refuse_port)
    monkeypatch.setattr(lancer, "start_llamafile", start_runtime)

    with pytest.raises(lancer.LauncherError, match="port occupé"):
        lancer._try_models_in_cascade(
            tmp_path / "llamafile",
            [tmp_path / "model.gguf"],
        )

    start_runtime.assert_not_called()


def test_lancer_uses_sh_c_on_unix(tmp_path):
    binary = tmp_path / "runtime binary"
    gguf = tmp_path / "model file.gguf"
    popen = MagicMock()
    expected_args = [
        str(binary),
        "-m",
        str(gguf),
        "--server",
        "--log-file",
        str(lancer.ENGINE_LOG),
        "--host",
        "127.0.0.1",
        "--port",
        "8080",
        *lancer.RUNTIME_OPTIONS,
    ]
    with (
        patch("lancer.platform.system", return_value="Linux"),
        patch("lancer.subprocess.Popen", popen),
    ):
        lancer.start_llamafile(binary, gguf, "127.0.0.1", 8080)

    command = popen.call_args.args[0]
    assert command[:2] == ["sh", "-c"]
    assert command[2].startswith("exec ")
    assert shlex.split(command[2][len("exec ") :]) == expected_args
    assert popen.call_args.kwargs["start_new_session"] is True
    assert expected_args.index("-m") < expected_args.index("--server")


def test_lancer_uses_exec_on_unix(tmp_path):
    binary = tmp_path / "runtime binary"
    gguf = tmp_path / "model file.gguf"
    with (
        patch("lancer.platform.system", return_value="Linux"),
        patch("lancer.subprocess.Popen") as popen,
    ):
        lancer.start_llamafile(binary, gguf, "127.0.0.1", 8080)

    command = popen.call_args.args[0]
    assert command[:2] == ["sh", "-c"]
    assert command[2].startswith("exec ")
    assert str(binary) in shlex.split(command[2])


def test_lancer_uses_start_new_session_on_macos(tmp_path):
    with (
        patch("lancer.platform.system", return_value="Darwin"),
        patch("lancer.subprocess.Popen") as popen,
    ):
        lancer.start_llamafile(
            tmp_path / "llamafile",
            tmp_path / "model.gguf",
            "127.0.0.1",
            8080,
        )

    assert popen.call_args.args[0][:2] == ["sh", "-c"]
    assert popen.call_args.kwargs["start_new_session"] is True


def test_lancer_windows_remains_direct_without_new_session(tmp_path):
    binary = tmp_path / "llamafile.exe"
    gguf = tmp_path / "model.gguf"
    with (
        patch("lancer.platform.system", return_value="Windows"),
        patch.object(lancer.subprocess, "CREATE_NEW_CONSOLE", 0x10, create=True),
        patch("lancer.subprocess.Popen") as popen,
    ):
        lancer.start_llamafile(binary, gguf, "127.0.0.1", 8080)

    command = popen.call_args.args[0]
    assert command[0] == str(binary)
    assert command[1:3] == ["-m", str(gguf)]
    assert "sh" not in command
    assert "start_new_session" not in popen.call_args.kwargs
    assert popen.call_args.kwargs["creationflags"] == 0x10


def test_lancer_windows_does_not_redirect_logs(tmp_path):
    with (
        patch("lancer.platform.system", return_value="Windows"),
        patch.object(lancer.subprocess, "CREATE_NEW_CONSOLE", 0x10, create=True),
        patch("lancer.subprocess.Popen") as popen,
    ):
        lancer.start_llamafile(
            tmp_path / "llamafile.exe",
            tmp_path / "model.gguf",
            "127.0.0.1",
            8080,
        )

    assert popen.call_args.kwargs["creationflags"] == 0x10
    assert "stdout" not in popen.call_args.kwargs
    assert "stderr" not in popen.call_args.kwargs


def test_launcher_stops_llamafile_when_model_verification_fails(tmp_path, monkeypatch):
    binary = tmp_path / "llamafile.exe"
    binary.touch()
    model = tmp_path / "model.gguf"
    model.touch()
    runtime_process = MagicMock()
    runtime_process.poll.return_value = None

    monkeypatch.setattr(lancer, "IS_FROZEN", False)
    monkeypatch.setattr(lancer, "PROXY_LOG", tmp_path / "proxy.log")
    monkeypatch.setattr(lancer, "get_runtime_binary", lambda: binary)
    monkeypatch.setattr(
        lancer,
        "_model_fallback_candidates",
        lambda *args, **kwargs: [model],
    )

    with (
        patch("lancer.platform.system", return_value="Windows"),
        patch.object(lancer, "_run_model_health", return_value=0),
        patch.object(lancer, "start_llamafile", return_value=runtime_process),
        patch.object(
            lancer,
            "_wait_for_service",
            side_effect=lancer.LauncherError("modèle invalide"),
        ),
        patch.object(lancer.subprocess, "Popen") as start_proxy,
    ):
        assert lancer.main() == 1

    start_proxy.assert_not_called()
    runtime_process.terminate.assert_called_once_with()
    runtime_process.wait.assert_called_once_with(timeout=5)


def test_launcher_finally_stops_proxy_but_not_llamafile(tmp_path, monkeypatch):
    binary = tmp_path / "llamafile.exe"
    model = tmp_path / "model.gguf"
    binary.write_bytes(b"runtime")
    model.write_bytes(b"model")
    runtime_process = MagicMock()
    runtime_process.poll.return_value = None
    proxy_process = MagicMock()
    proxy_process.poll.return_value = 1
    proxy_process.stdout = MagicMock()
    stop_process = MagicMock()

    monkeypatch.setattr(lancer, "IS_FROZEN", False)
    monkeypatch.setattr(lancer, "PROXY_LOG", tmp_path / "dist" / "proxy.log")
    monkeypatch.setattr(lancer, "get_runtime_binary", lambda: binary)
    monkeypatch.setattr(
        lancer,
        "_model_fallback_candidates",
        lambda *args, **kwargs: [model],
    )
    monkeypatch.setattr(
        lancer,
        "_try_models_in_cascade",
        lambda *args, **kwargs: (runtime_process, model),
    )

    with (
        patch("lancer.platform.system", return_value="Windows"),
        patch.object(lancer, "_run_model_health", return_value=0),
        patch.object(lancer, "_wait_for_service", return_value=None),
        patch.object(lancer.subprocess, "Popen", return_value=proxy_process),
        patch.object(lancer.threading, "Thread") as thread,
        patch.object(lancer, "_stop_process", stop_process),
        patch.object(lancer.webbrowser, "open", return_value=True),
        patch.object(lancer.time, "sleep"),
    ):
        thread.return_value.start.return_value = None
        assert lancer.main() == 1

    stop_process.assert_called_once_with(proxy_process)
    runtime_process.terminate.assert_not_called()


def test_lancer_exe_mode_does_not_pipe_proxy(tmp_path, monkeypatch):
    binary = tmp_path / "llamafile.exe"
    model = tmp_path / "model.gguf"
    binary.write_bytes(b"runtime")
    model.write_bytes(b"model")
    runtime_process = MagicMock()
    runtime_process.poll.return_value = None
    proxy_process = MagicMock()
    proxy_process.poll.return_value = None
    proxy_process.stdout = None
    stop_process = MagicMock()

    monkeypatch.setattr(lancer, "IS_FROZEN", False)
    monkeypatch.setattr(lancer, "PROXY_LOG", tmp_path / "dist" / "proxy.log")
    monkeypatch.setattr(lancer, "get_runtime_binary", lambda: binary)
    monkeypatch.setattr(
        lancer,
        "_model_fallback_candidates",
        lambda *args, **kwargs: [model],
    )
    monkeypatch.setattr(
        lancer,
        "_try_models_in_cascade",
        lambda *args, **kwargs: (runtime_process, model),
    )

    with (
        patch.object(lancer.sys, "frozen", True, create=True),
        patch("lancer.platform.system", return_value="Windows"),
        patch.object(lancer, "_run_model_health", return_value=0),
        patch.object(lancer, "_wait_for_service") as wait_for_service,
        patch.object(lancer.subprocess, "Popen", return_value=proxy_process) as popen,
        patch.object(lancer.threading, "Thread") as thread,
        patch.object(lancer, "_stop_process", stop_process),
        patch.object(lancer.webbrowser, "open", return_value=True),
        patch.object(lancer.time, "sleep", side_effect=KeyboardInterrupt),
    ):
        assert lancer.main() == 0

    assert popen.call_args.kwargs["stdout"] is None
    assert popen.call_args.kwargs["stderr"].name == str(tmp_path / "dist" / "proxy.log")
    assert wait_for_service.call_args_list[0].args[-1] is None
    thread.assert_not_called()
    stop_process.assert_called_once_with(proxy_process)


def test_lancer_windows_uses_direct_popen(tmp_path):
    binary = tmp_path / "llamafile.exe"
    gguf = tmp_path / "model.gguf"
    expected_args = [
        str(binary),
        "-m",
        str(gguf),
        "--server",
        "--log-file",
        str(lancer.ENGINE_LOG),
        "--host",
        "127.0.0.1",
        "--port",
        "8080",
        *lancer.RUNTIME_OPTIONS,
    ]
    with (
        patch("lancer.platform.system", return_value="Windows"),
        patch.object(lancer.subprocess, "CREATE_NEW_CONSOLE", 0x10, create=True),
        patch("lancer.subprocess.Popen") as popen,
    ):
        lancer.start_llamafile(
            binary,
            gguf,
            "127.0.0.1",
            8080,
        )

    assert popen.call_args.args[0] == expected_args
    assert popen.call_args.kwargs["cwd"] == PROJECT_ROOT
    assert popen.call_args.kwargs["creationflags"] == 0x10


def test_lancer_windows_uses_new_console_no_redirect(tmp_path):
    with (
        patch("lancer.platform.system", return_value="Windows"),
        patch.object(lancer.subprocess, "CREATE_NEW_CONSOLE", 0x10, create=True),
        patch("lancer.subprocess.Popen") as popen,
    ):
        lancer.start_llamafile(
            tmp_path / "llamafile.exe",
            tmp_path / "model.gguf",
            "127.0.0.1",
            8080,
        )

    assert (
        popen.call_args.kwargs["creationflags"] == lancer.subprocess.CREATE_NEW_CONSOLE
    )
    assert popen.call_args.kwargs.get("stdout") is None
    assert popen.call_args.kwargs.get("stderr") is None


def test_fallback_cascade_first_fails_previous_ok(tmp_path, monkeypatch):
    selected = tmp_path / "selected.gguf"
    previous = tmp_path / "previous.gguf"
    selected.touch()
    previous.touch()
    processes = [MagicMock(), MagicMock()]
    active = []

    monkeypatch.setattr(lancer, "ENGINE_LOG", tmp_path / "engine.log")
    monkeypatch.setattr(lancer, "_stop_process", lambda process: None)
    monkeypatch.setattr(lancer, "_run_model_health", lambda *args: 0)
    monkeypatch.setattr(
        lancer,
        "_wait_for_service",
        MagicMock(
            side_effect=[
                lancer.LauncherError("modèle sélectionné planté"),
                None,
            ]
        ),
    )
    monkeypatch.setattr(
        lancer,
        "start_llamafile",
        lambda *args, **kwargs: processes.pop(0),
    )
    monkeypatch.setattr(
        model_health,
        "set_active_model",
        lambda path, **kwargs: active.append(Path(path)),
    )

    _, loaded = lancer._try_models_in_cascade(
        tmp_path / "llamafile.exe",
        [selected, previous],
        tmp_path / "proxy.log",
    )

    assert loaded == previous
    assert active == [previous]


def test_fallback_cascade_first_and_previous_fail_default_ok(
    tmp_path,
    monkeypatch,
):
    selected = tmp_path / "selected.gguf"
    previous = tmp_path / "previous.gguf"
    default = tmp_path / "Qwen3-4B-Q4_K_M.gguf"
    for path in (selected, previous, default):
        path.touch()
    processes = [MagicMock(), MagicMock(), MagicMock()]
    active = []

    monkeypatch.setattr(lancer, "ENGINE_LOG", tmp_path / "engine.log")
    monkeypatch.setattr(lancer, "_stop_process", lambda process: None)
    monkeypatch.setattr(lancer, "_run_model_health", lambda *args: 0)
    monkeypatch.setattr(
        lancer,
        "_wait_for_service",
        MagicMock(
            side_effect=[
                lancer.LauncherError("sélectionné planté"),
                lancer.LauncherError("précédent planté"),
                None,
            ]
        ),
    )
    monkeypatch.setattr(
        lancer,
        "start_llamafile",
        lambda *args, **kwargs: processes.pop(0),
    )
    monkeypatch.setattr(
        model_health,
        "set_active_model",
        lambda path, **kwargs: active.append(Path(path)),
    )

    _, loaded = lancer._try_models_in_cascade(
        tmp_path / "llamafile.exe",
        [selected, previous, default],
        tmp_path / "proxy.log",
    )

    assert loaded == default
    assert active == [default]


def test_fallback_cascade_all_fail_clean_exit(tmp_path, monkeypatch):
    candidates = [
        tmp_path / "selected.gguf",
        tmp_path / "previous.gguf",
        tmp_path / "default.gguf",
    ]
    for path in candidates:
        path.touch()
    processes = [MagicMock(), MagicMock(), MagicMock()]
    stopped = []

    monkeypatch.setattr(lancer, "ENGINE_LOG", tmp_path / "engine.log")
    monkeypatch.setattr(lancer, "_stop_process", stopped.append)
    monkeypatch.setattr(lancer, "_run_model_health", lambda *args: 0)
    monkeypatch.setattr(
        lancer,
        "_wait_for_service",
        MagicMock(
            side_effect=[
                lancer.LauncherError("sélectionné planté"),
                lancer.LauncherError("précédent planté"),
                lancer.LauncherError("défaut planté"),
            ]
        ),
    )
    monkeypatch.setattr(
        lancer,
        "start_llamafile",
        lambda *args, **kwargs: processes.pop(0),
    )

    with pytest.raises(lancer.LauncherError) as exc:
        lancer._try_models_in_cascade(
            tmp_path / "llamafile.exe",
            candidates,
            tmp_path / "proxy.log",
        )

    assert "Tous les modèles candidats ont échoué" in str(exc.value)
    assert len(stopped) == 3


def test_fallback_state_consistent_after_cascade(tmp_path, monkeypatch):
    db_path = tmp_path / "memory.db"
    citadelle_memory.migrate_to_v6(db_path)
    selected = tmp_path / "selected.gguf"
    previous = tmp_path / "previous.gguf"
    selected.touch()
    previous.touch()
    citadelle_memory.set_setting(
        "current_model_path",
        str(selected),
        db_path=db_path,
    )
    citadelle_memory.set_setting(
        "previous_model_path",
        str(previous),
        db_path=db_path,
    )
    mirror = tmp_path / "dist" / ".current_model"
    monkeypatch.setattr(lancer, "CURRENT_MODEL_FILE", mirror)
    monkeypatch.setattr(model_health, "CURRENT_MODEL_FILE", mirror)
    monkeypatch.setattr(lancer, "ENGINE_LOG", tmp_path / "engine.log")
    monkeypatch.setattr(lancer, "_stop_process", lambda process: None)
    monkeypatch.setattr(lancer, "_run_model_health", lambda *args: 0)
    monkeypatch.setattr(lancer, "_wait_for_service", lambda *args: None)
    monkeypatch.setattr(
        lancer,
        "start_llamafile",
        lambda *args, **kwargs: MagicMock(),
    )

    _, loaded = lancer._try_models_in_cascade(
        tmp_path / "llamafile.exe",
        [previous],
        tmp_path / "proxy.log",
        db_path=db_path,
    )

    assert loaded == previous
    assert mirror.read_text(encoding="utf-8").strip() == str(previous)
    assert citadelle_memory.get_setting(
        "current_model_path",
        db_path=db_path,
    ) == str(previous)
    assert citadelle_memory.get_setting(
        "previous_model_path",
        db_path=db_path,
    ) == str(previous)


def test_fallback_relaunch_idempotent(tmp_path, monkeypatch):
    selected = tmp_path / "selected.gguf"
    previous = tmp_path / "previous.gguf"
    default = tmp_path / "default.gguf"
    for path in (selected, previous, default):
        path.touch()
    monkeypatch.setattr(
        lancer,
        "get_setting",
        lambda key: (
            str(selected)
            if key == "current_model_path"
            else str(previous)
            if key == "previous_model_path"
            else None
        ),
    )
    monkeypatch.setattr(lancer, "_run_model_health", lambda *args: 0)
    monkeypatch.setattr(lancer, "DEFAULT_MODEL", default)

    candidates = lancer._model_fallback_candidates(tmp_path / "proxy.log")

    assert candidates == [
        selected.resolve(),
        previous.resolve(),
        default.resolve(),
    ]
    assert lancer.select_model_path(tmp_path / "proxy.log") == selected.resolve()


def test_fallback_reselect_whitelisted_model(tmp_path, monkeypatch):
    previous = tmp_path / "previous.gguf"
    reselected = tmp_path / "reselected.gguf"
    default = tmp_path / "default.gguf"
    for path in (previous, reselected, default):
        path.touch()
    monkeypatch.setattr(
        lancer,
        "get_setting",
        lambda key: (
            str(reselected)
            if key == "current_model_path"
            else str(previous)
            if key == "previous_model_path"
            else None
        ),
    )
    monkeypatch.setattr(lancer, "_run_model_health", lambda *args: 0)
    monkeypatch.setattr(lancer, "DEFAULT_MODEL", default)

    candidates = lancer._model_fallback_candidates(tmp_path / "proxy.log")

    assert candidates[0] == reselected.resolve()
    assert previous.resolve() in candidates


def test_engine_error_captured_in_log(tmp_path, monkeypatch):
    candidate = tmp_path / "selected.gguf"
    candidate.touch()
    proxy_log = tmp_path / "proxy.log"
    engine_log = tmp_path / "engine.log"
    monkeypatch.setattr(lancer, "ENGINE_LOG", engine_log)
    monkeypatch.setattr(lancer, "_stop_process", lambda process: None)
    monkeypatch.setattr(lancer, "_run_model_health", lambda *args: 0)
    monkeypatch.setattr(
        lancer,
        "start_llamafile",
        lambda *args, **kwargs: MagicMock(),
    )

    def fail_wait(*args, **kwargs):
        engine_log.write_text(
            "unknown model architecture: qwen4exp",
            encoding="utf-8",
        )
        raise lancer.LauncherError("llamafile a planté")

    monkeypatch.setattr(lancer, "_wait_for_service", fail_wait)

    with pytest.raises(lancer.LauncherError):
        lancer._try_models_in_cascade(
            tmp_path / "llamafile.exe",
            [candidate],
            proxy_log,
        )

    assert "qwen4exp" in engine_log.read_text(encoding="utf-8")
    assert "qwen4exp" in proxy_log.read_text(encoding="utf-8")


def test_fallback_non_whitelisted_previous_refused(tmp_path, monkeypatch):
    selected = tmp_path / "selected.gguf"
    previous = tmp_path / "previous.gguf"
    default = tmp_path / "default.gguf"
    for path in (selected, previous, default):
        path.touch()
    monkeypatch.setattr(
        lancer,
        "get_setting",
        lambda key: (
            str(selected)
            if key == "current_model_path"
            else str(previous)
            if key == "previous_model_path"
            else None
        ),
    )
    monkeypatch.setattr(lancer, "DEFAULT_MODEL", default)

    def health(args, *rest):
        candidate = Path(args[-1])
        return 1 if candidate == previous.resolve() else 0

    monkeypatch.setattr(lancer, "_run_model_health", health)

    candidates = lancer._model_fallback_candidates(tmp_path / "proxy.log")

    assert candidates == [selected.resolve(), default.resolve()]

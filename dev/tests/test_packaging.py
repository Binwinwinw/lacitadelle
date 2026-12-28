import sys
from pathlib import Path
from unittest.mock import patch

import pytest

TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS_DIR))

import creer_archive
import paths


def _populate_archive_files(root: Path, skip: set[str] | None = None) -> None:
    for name in creer_archive.ARCHIVE_FILES:
        if skip and name in skip:
            continue
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()


def test_archive_excludes_unlisted_local_files(tmp_path, monkeypatch):
    monkeypatch.setattr(creer_archive, "PROJECT_ROOT", tmp_path)
    _populate_archive_files(tmp_path)
    unlisted = {
        "local_socle.txt",
        ".memory/secret.md",
        "dev/tools/local.py",
        "dev/tests/local.py",
        "dev/tools/tests/local.py",
    }
    for name in unlisted:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    assert unlisted.isdisjoint(name for _, name in creer_archive.collect_files())


def test_archive_rejects_missing_required_file(tmp_path, monkeypatch):
    monkeypatch.setattr(creer_archive, "PROJECT_ROOT", tmp_path)
    _populate_archive_files(tmp_path, {"dev/tools/chat.py"})

    with pytest.raises(FileNotFoundError, match="Fichier requis absent"):
        creer_archive.collect_files()


def test_archive_rejects_non_regular_required_file(tmp_path, monkeypatch):
    monkeypatch.setattr(creer_archive, "PROJECT_ROOT", tmp_path)
    _populate_archive_files(tmp_path)
    path = tmp_path / "dev/tools/chat.py"
    path.unlink()
    path.mkdir()

    with pytest.raises(ValueError, match="Fichier requis non régulier"):
        creer_archive.collect_files()


def test_archive_rejects_oversized_required_file(tmp_path, monkeypatch):
    monkeypatch.setattr(creer_archive, "PROJECT_ROOT", tmp_path)
    _populate_archive_files(tmp_path)
    (tmp_path / "dev/tools/chat.py").write_bytes(b"x")
    monkeypatch.setattr(creer_archive, "MAX_FILE_SIZE", 0)

    with pytest.raises(ValueError, match="Fichier requis trop volumineux"):
        creer_archive.collect_files()


def test_archive_rejects_symlink_required_file(tmp_path, monkeypatch):
    monkeypatch.setattr(creer_archive, "PROJECT_ROOT", tmp_path)
    _populate_archive_files(tmp_path)
    path = tmp_path / "dev/tools/chat.py"
    path.unlink()
    target = tmp_path / "outside.py"
    target.write_text("pass", encoding="utf-8")
    try:
        path.symlink_to(target)
    except OSError:
        pytest.skip("Les liens symboliques ne sont pas disponibles")

    with pytest.raises(ValueError, match="Fichier requis non régulier"):
        creer_archive.collect_files()


def test_archive_excludes_repository_map():
    assert "dev/docs/CARTE-DEPOT.md" not in {
        name for _, name in creer_archive.collect_files()
    }


def test_archive_includes_only_approved_documents():
    assert {
        name for _, name in creer_archive.collect_files()
        if name.startswith("dev/docs/")
    } == {
        "dev/docs/ARCHITECTURE.md",
        "dev/docs/BACKLOG.md",
        "dev/docs/ETAT-PROJET.md",
        "dev/docs/MODELES-TESTES.md",
        "dev/docs/RUNBOOK.md",
    }


def test_get_user_data_dir_windows(tmp_path):
    appdata = tmp_path / "Roaming"
    with (
        patch("paths.platform.system", return_value="Windows"),
        patch.dict("os.environ", {"APPDATA": str(appdata)}),
    ):
        assert paths.get_user_data_dir() == appdata / "LaCitadelle"


def test_get_user_data_dir_macos(tmp_path):
    with (
        patch("paths.platform.system", return_value="Darwin"),
        patch.object(Path, "home", return_value=tmp_path),
    ):
        assert paths.get_user_data_dir() == (
            tmp_path / "Library" / "Application Support" / "LaCitadelle"
        )


def test_get_user_data_dir_linux(tmp_path):
    data_home = tmp_path / "xdg-data"
    with (
        patch("paths.platform.system", return_value="Linux"),
        patch.dict("os.environ", {"XDG_DATA_HOME": str(data_home)}),
    ):
        assert paths.get_user_data_dir() == data_home / "LaCitadelle"


def test_get_user_data_dir_linux_ignores_relative_xdg_home(tmp_path):
    with (
        patch("paths.platform.system", return_value="Linux"),
        patch("paths.Path.home", return_value=tmp_path),
        patch.dict("os.environ", {"XDG_DATA_HOME": "relative-data"}),
    ):
        assert paths.get_user_data_dir() == (
            tmp_path / ".local" / "share" / "LaCitadelle"
        )


def test_get_app_dir_in_development():
    with patch.object(paths.sys, "frozen", False, create=True):
        assert paths.get_app_dir() == Path(__file__).resolve().parents[2]


def test_get_app_and_bundle_dirs_when_frozen(tmp_path):
    executable_dir = tmp_path / "application"
    bundle_dir = tmp_path / "onefile-temp"
    executable_dir.mkdir()
    bundle_dir.mkdir()
    with (
        patch.object(paths.sys, "frozen", True, create=True),
        patch.object(
            paths.sys,
            "executable",
            str(executable_dir / "LaCitadelle.exe"),
        ),
        patch.object(paths.sys, "_MEIPASS", str(bundle_dir), create=True),
    ):
        assert paths.get_app_dir() == executable_dir
        assert paths.get_bundle_dir() == bundle_dir


def test_frozen_worker_dispatch_precedes_application_imports():
    launcher = (TOOLS_DIR / "lancer.py").read_text(encoding="utf-8")
    spec = (TOOLS_DIR / "packaging" / "build.spec").read_text(encoding="utf-8")

    dispatch = launcher.index('--citadelle-structured-worker')
    first_application_import = min(
        launcher.index("import bootstrap"),
        launcher.index("import model_health"),
    )

    assert dispatch < first_application_import
    assert 'sys.path.insert(0, str(Path(sys._MEIPASS)' in launcher
    assert '"nodes.structured_worker"' in spec
    assert '"nodes.extract_structured"' in spec

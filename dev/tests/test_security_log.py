"""Tests pour le journal de sécurité dédié security_log."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

import security_log


def test_log_security_creates_dedicated_file(tmp_path: Path) -> None:
    """L'événement [security] est écrit dans security.log (créé si absent)."""
    log_file = tmp_path / "security.log"
    with patch.object(security_log, "SECURITY_LOG_FILE", log_file):
        security_log.log_security("Changement modele", "admin -> C:/models/Qwen3-4B-Q4_K_M.gguf")

    assert log_file.is_file()
    content = log_file.read_text(encoding="utf-8")
    assert "[security] Changement modele" in content
    assert "admin -> C:/models/Qwen3-4B-Q4_K_M.gguf" in content
    assert "T" in content and "Z" in content  # horodatage ISO


def test_log_security_appends_without_overwriting(tmp_path: Path) -> None:
    """Les événements successifs s'ajoutent sans écraser l'existant."""
    log_file = tmp_path / "security.log"
    with patch.object(security_log, "SECURITY_LOG_FILE", log_file):
        security_log.log_security("Premier événement")
        security_log.log_security("Deuxième événement")

    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert "[security] Premier événement" in lines[0]
    assert "[security] Deuxième événement" in lines[1]


def test_log_security_without_detail(tmp_path: Path) -> None:
    """Un appel sans détail écrit quand même l'événement."""
    log_file = tmp_path / "security.log"
    with patch.object(security_log, "SECURITY_LOG_FILE", log_file):
        security_log.log_security("Rollback refusé")

    content = log_file.read_text(encoding="utf-8")
    assert "[security] Rollback refusé" in content
    assert ":" not in content.split("[security] ")[1].split("\n")[0]


def test_log_security_absorbs_io_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Une erreur d'écriture ne fait pas planter l'appelant."""
    inacessible = tmp_path / "nested" / "security.log"
    # On rend le dossier parent inexistant et non créable (droit en lecture seule)
    monkeypatch.setattr(
        security_log,
        "SECURITY_LOG_FILE",
        tmp_path / "readonly_dir" / "security.log",
    )
    (tmp_path / "readonly_dir").mkdir()
    (tmp_path / "readonly_dir").chmod(0o444)
    try:
        # Ne doit pas lever d'exception même si l'écriture échoue
        security_log.log_security("Quelque chose")
    finally:
        (tmp_path / "readonly_dir").chmod(0o755)

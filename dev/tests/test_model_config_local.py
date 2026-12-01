"""Tests for local model-profile overrides."""

import importlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

citadelle_memory = importlib.import_module("citadelle_memory")
login_server = importlib.import_module("login_server")

ORNITH = "Ornith-1.5-9B-Q4_K_M.gguf"


def _write_json(path: Path, value) -> bytes:
    content = json.dumps(value).encode("utf-8")
    path.write_bytes(content)
    return content


def _configure_paths(monkeypatch, tmp_path: Path, default_config: dict):
    default_path = tmp_path / "llamafile_config.json"
    _write_json(default_path, default_config)
    data_dir = tmp_path / "citadelle_data"
    data_dir.mkdir()
    monkeypatch.setattr(login_server, "MODEL_PROFILE_CONFIG_PATH", default_path)
    monkeypatch.setattr(citadelle_memory, "CITADELLE_DATA_DIR", data_dir)
    return default_path, data_dir / "llamafile_config.local.json"


def _default_config() -> dict:
    return {
        "version": "0.10.6",
        "assets": {"runtime-universal": {"url": "https://example.invalid"}},
        "model_profiles": {
            ORNITH: {
                "context_budget_tokens": 16_000,
                "max_response_tokens": 4_096,
                "thinking_toggle": True,
            },
            "other.gguf": {
                "context_budget_tokens": 8_000,
                "max_response_tokens": 2_048,
                "thinking_toggle": False,
            },
        },
    }


def test_missing_local_file_keeps_versioned_profile_unchanged(
    tmp_path,
    monkeypatch,
    capsys,
):
    default_path, local_path = _configure_paths(
        monkeypatch,
        tmp_path,
        _default_config(),
    )
    before = default_path.read_bytes()

    profile = login_server._get_chat_model_profile(ORNITH)

    assert (
        profile.context_budget_tokens,
        profile.max_response_tokens,
        profile.thinking_toggle,
    ) == (16_000, 4_096, True)
    assert not local_path.exists()
    assert default_path.read_bytes() == before
    assert capsys.readouterr().err == ""


def test_local_profile_overrides_only_its_keys_and_preserves_other_profiles(
    tmp_path,
    monkeypatch,
    capsys,
):
    default = _default_config()
    default_path, local_path = _configure_paths(monkeypatch, tmp_path, default)
    local_content = _write_json(local_path, {
        "model_profiles": {
            ORNITH: {"thinking_toggle": False},
        },
    })
    default_content = default_path.read_bytes()

    effective = login_server._load_model_profile_config()

    assert effective["model_profiles"][ORNITH] == {
        "context_budget_tokens": 16_000,
        "max_response_tokens": 4_096,
        "thinking_toggle": False,
    }
    assert effective["model_profiles"]["other.gguf"] == (
        default["model_profiles"]["other.gguf"]
    )
    assert effective["assets"] == default["assets"]
    assert default_path.read_bytes() == default_content
    assert local_path.read_bytes() == local_content
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize(
    ("invalid_key", "invalid_value", "valid_key", "valid_value"),
    [
        ("thinking_toggle", "false", "max_response_tokens", 3_000),
        ("context_budget_tokens", -1, "thinking_toggle", False),
        ("context_budget_tokens", 0, "max_response_tokens", 3_000),
        ("context_budget_tokens", None, "thinking_toggle", False),
        ("max_response_tokens", "4096", "thinking_toggle", False),
        ("max_response_tokens", 0, "context_budget_tokens", 12_000),
        ("max_response_tokens", None, "thinking_toggle", False),
    ],
)
def test_invalid_local_values_are_ignored_and_other_valid_keys_apply(
    tmp_path,
    monkeypatch,
    capsys,
    invalid_key,
    invalid_value,
    valid_key,
    valid_value,
):
    _configure_paths(monkeypatch, tmp_path, _default_config())
    local = {
        invalid_key: invalid_value,
        valid_key: valid_value,
    }
    _write_json(
        citadelle_memory.CITADELLE_DATA_DIR / "llamafile_config.local.json",
        {"model_profiles": {ORNITH: local}},
    )

    profile = login_server._get_chat_model_profile(ORNITH)
    warning = capsys.readouterr().err

    defaults = _default_config()["model_profiles"][ORNITH]
    assert getattr(profile, invalid_key) == defaults[invalid_key]
    assert getattr(profile, valid_key) == valid_value
    assert "surcharge locale" in warning.lower()


def test_unknown_key_and_incomplete_unknown_profile_are_ignored_with_warning(
    tmp_path,
    monkeypatch,
    capsys,
):
    _configure_paths(monkeypatch, tmp_path, _default_config())
    _write_json(
        citadelle_memory.CITADELLE_DATA_DIR / "llamafile_config.local.json",
        {
            "model_profiles": {
                ORNITH: {
                    "thinking_toggle": False,
                    "thinkng_toggle": True,
                },
                "new.gguf": {"thinking_toggle": False},
            },
        },
    )

    effective = login_server._load_model_profile_config()
    warning = capsys.readouterr().err

    assert effective["model_profiles"][ORNITH]["thinking_toggle"] is False
    assert "thinkng_toggle" not in effective["model_profiles"][ORNITH]
    assert "new.gguf" not in effective["model_profiles"]
    assert "clé de profil inconnue" in warning.lower()
    assert "profil inconnu" in warning.lower()


def test_complete_unknown_profile_is_accepted(tmp_path, monkeypatch):
    local = {
        "context_budget_tokens": 10_000,
        "max_response_tokens": 2_500,
        "thinking_toggle": False,
    }
    _configure_paths(monkeypatch, tmp_path, _default_config())
    _write_json(
        citadelle_memory.CITADELLE_DATA_DIR / "llamafile_config.local.json",
        {"model_profiles": {"new.gguf": local}},
    )

    profile = login_server._get_chat_model_profile("new.gguf")
    assert (
        profile.context_budget_tokens,
        profile.max_response_tokens,
        profile.thinking_toggle,
    ) == (10_000, 2_500, False)


def test_unreadable_local_path_warns_and_falls_back_to_defaults(
    tmp_path,
    monkeypatch,
    capsys,
):
    _configure_paths(monkeypatch, tmp_path, _default_config())
    (citadelle_memory.CITADELLE_DATA_DIR / "llamafile_config.local.json").mkdir()

    profile = login_server._get_chat_model_profile(ORNITH)

    assert profile.thinking_toggle is True
    assert "surcharge locale" in capsys.readouterr().err.lower()


@pytest.mark.parametrize(
    "content",
    [
        b"{invalid json",
        b"[]",
        b'{"model_profiles": []}',
    ],
)
def test_invalid_local_file_warns_and_falls_back_to_defaults(
    tmp_path,
    monkeypatch,
    capsys,
    content,
):
    _configure_paths(monkeypatch, tmp_path, _default_config())
    (citadelle_memory.CITADELLE_DATA_DIR / "llamafile_config.local.json").write_bytes(
        content
    )
    before = login_server._load_model_profile_config()

    profile = login_server._get_chat_model_profile(ORNITH)
    warning = capsys.readouterr().err

    assert profile.thinking_toggle is True
    assert before["model_profiles"][ORNITH]["thinking_toggle"] is True
    assert "surcharge locale" in warning.lower()


def test_invalid_local_warning_is_emitted_once_per_cause(
    tmp_path,
    monkeypatch,
    capsys,
):
    _configure_paths(monkeypatch, tmp_path, _default_config())
    (citadelle_memory.CITADELLE_DATA_DIR / "llamafile_config.local.json").write_text(
        "{invalid json",
        encoding="utf-8",
    )

    login_server._get_chat_model_profile(ORNITH)
    login_server._get_chat_model_profile(ORNITH)

    warning = capsys.readouterr().err
    assert warning.lower().count("surcharge locale") == 1


def test_local_assets_are_ignored_with_warning(tmp_path, monkeypatch, capsys):
    default = _default_config()
    _configure_paths(monkeypatch, tmp_path, default)
    _write_json(
        citadelle_memory.CITADELLE_DATA_DIR / "llamafile_config.local.json",
        {
            "assets": {"runtime-universal": {"url": "file:///unexpected"}},
            "model_profiles": {ORNITH: {"thinking_toggle": False}},
        },
    )

    effective = login_server._load_model_profile_config()
    warning = capsys.readouterr().err

    assert effective["assets"] == default["assets"]
    assert effective["model_profiles"][ORNITH]["thinking_toggle"] is False
    assert "assets" in warning.lower()
    assert "ignor" in warning.lower()


def test_local_path_uses_user_data_dir_not_frozen_bundle(
    tmp_path,
    monkeypatch,
):
    frozen_bundle = tmp_path / "_MEIPASS"
    user_data = tmp_path / "AppData" / "Roaming" / "LaCitadelle" / "citadelle_data"
    monkeypatch.setattr(
        login_server,
        "MODEL_PROFILE_CONFIG_PATH",
        frozen_bundle / "dev" / "tools" / "llamafile_config.json",
    )
    monkeypatch.setattr(citadelle_memory, "CITADELLE_DATA_DIR", user_data)

    assert login_server._local_model_profile_config_path() == (
        user_data / "llamafile_config.local.json"
    )
    assert not login_server._local_model_profile_config_path().is_relative_to(
        frozen_bundle
    )


def test_tests_use_temp_data_dir_not_repository_local_config(
    tmp_path,
    monkeypatch,
):
    repository_data = citadelle_memory.CITADELLE_DATA_DIR
    temporary_data = tmp_path / "citadelle_data"
    monkeypatch.setattr(citadelle_memory, "CITADELLE_DATA_DIR", temporary_data)

    path = login_server._local_model_profile_config_path()

    assert path == temporary_data / "llamafile_config.local.json"
    assert path.parent != repository_data

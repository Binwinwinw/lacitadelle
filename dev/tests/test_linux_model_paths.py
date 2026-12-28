import json
import sys
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "dev" / "tools"))

from dev.tools import lancer, settings


def test_linux_ignores_windows_model_path():
    windows_path = r"D:\Hostinger\public_html\lacitadelle\model.gguf"

    with patch.object(lancer.platform, "system", return_value="Linux"):
        assert lancer._absolute_model_path(windows_path) is None


def test_linux_filters_windows_model_paths_from_allowed_models():
    windows_path = r"D:\Hostinger\public_html\lacitadelle\model.gguf"
    linux_path = "/home/user/model.gguf"
    raw_models = json.dumps([windows_path, linux_path])

    with (
        patch.object(settings.platform, "system", return_value="Linux"),
        patch.object(settings, "get_setting", return_value=raw_models),
    ):
        assert settings._get_allowed_models() == [linux_path]


def test_linux_keeps_absolute_model_path(tmp_path):
    model_path = tmp_path / "model.gguf"

    with patch.object(lancer.platform, "system", return_value="Linux"):
        assert lancer._absolute_model_path(model_path) == model_path

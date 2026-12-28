import os
import platform
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(platform.system() == "Windows", reason="wrappers Unix")
@pytest.mark.parametrize(
    "wrapper_name",
    ("install.sh", "lancer.sh", "install.command", "lancer.command"),
)
def test_unix_wrappers_are_executable(wrapper_name):
    wrapper = PROJECT_ROOT / wrapper_name

    assert wrapper.is_file()
    assert os.access(wrapper, os.X_OK)

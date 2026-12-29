import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "examples"))

from make_examples import made_up  # noqa: E402


@pytest.fixture
def red():
    return made_up("red", 41)


@pytest.fixture(autouse=True)
def no_real_radio(monkeypatch):
    """No test may reach the real Bluetooth of the machine it runs on."""
    def refuse():
        raise AssertionError("a test tried to open the real radio")
    monkeypatch.setattr("bulbctl.__main__.open_radio", refuse)

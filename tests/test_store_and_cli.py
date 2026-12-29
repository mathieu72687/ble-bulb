import json

import pytest
from conftest import ROOT
from make_examples import made_up

from bulbctl import __main__ as cli
from bulbctl import frame as fr
from bulbctl.store import Store


class FakeRadio:
    def __init__(self):
        self.sent = []

    def send(self, frame, ms):
        self.sent.append(frame)


@pytest.fixture
def learned(tmp_path):
    path = tmp_path / "learned.json"
    Store(path).add("red", made_up("red", 41))
    return path


def test_learning_moves_the_number_past_the_one_heard(learned):
    assert Store(learned).next == 42


def test_each_send_uses_one_number_and_never_goes_back(learned):
    assert [fr.number(Store(learned).take("red")) for _ in range(3)] == [42, 43, 44]
    Store(learned).add("blue", made_up("blue", 7))
    assert Store(learned).next == 45


def test_a_failed_send_still_uses_its_number(learned, monkeypatch):
    class Broken(FakeRadio):
        def send(self, frame, ms):
            raise RuntimeError("radio lost")
    monkeypatch.setattr(cli, "open_radio", Broken)
    assert cli.main(["--file", str(learned), "send", "red"]) == 1
    assert Store(learned).next == 43


def test_a_radio_that_does_not_open_costs_no_number(learned, monkeypatch):
    def off():
        raise RuntimeError("Bluetooth is off")
    monkeypatch.setattr(cli, "open_radio", off)
    assert cli.main(["--file", str(learned), "send", "red"]) == 1
    assert Store(learned).next == 42


def test_send(learned, monkeypatch):
    radio = FakeRadio()
    monkeypatch.setattr(cli, "open_radio", lambda: radio)
    assert cli.main(["--file", str(learned), "send", "red"]) == 0
    assert radio.sent == [made_up("red", 42)]


def test_dry_run_sends_nothing_and_uses_no_number(learned, capsys):
    before = learned.read_text()
    assert cli.main(["--file", str(learned), "send", "red", "--dry-run"]) == 0
    assert made_up("red", 42).hex(" ") in capsys.readouterr().out
    assert learned.read_text() == before


def test_the_last_number_is_refused_not_wrapped(learned):
    data = json.loads(learned.read_text())
    learned.write_text(json.dumps(data | {"sn": 0x10000}))
    with pytest.raises(ValueError):
        Store(learned).take("red")


def test_example_frames_are_never_sent():
    example = str(ROOT / "examples" / "made_up.json")
    assert cli.main(["--file", example, "send", "red", "--dry-run"]) == 0
    assert cli.main(["--file", example, "send", "red"]) == 1
    assert cli.main(["--file", example, "learn", "red"]) == 1


def test_a_frame_from_another_network_is_refused(learned):
    stranger = bytearray(made_up("blue", 50))
    stranger[1:3] = b"\xff\xff"
    stranger[25] = fr.last_check(bytes(stranger))
    with pytest.raises(ValueError, match="another network"):
        Store(learned).add("blue", bytes(stranger))

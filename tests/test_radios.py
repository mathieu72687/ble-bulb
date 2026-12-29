"""The two senders, against a simulated controller and a simulated CoreBluetooth. Nothing is transmitted."""
import struct
import sys

import pytest

from bulbctl import frame as fr
from bulbctl import linux


class FakeController:
    """Answers HCI commands like a controller, and hides its events until the socket asks for them."""

    def __init__(self, refuse=None):
        self.log, self.events, self.refuse, self.filter = [], [], refuse, None

    def setsockopt(self, level, option, value):
        assert (level, option, len(value)) == (0, 2, 16)
        self.filter = struct.unpack("<IIIH2x", value)

    def bind(self, address):
        assert address == (0,)

    def settimeout(self, seconds):
        pass

    def send(self, packet):
        kind, opcode, length = struct.unpack("<BHB", packet[:4])
        assert kind == 0x01 and length == len(packet) - 4
        self.log.append((opcode, packet[4:]))
        status = 0x0C if opcode == self.refuse else 0
        self.events += [bytes.fromhex("040e0401030c00"),                   # an answer to somebody else
                        b"\x04\x0e\x04\x01" + struct.pack("<HB", opcode, status)]

    def recv(self, size):
        if not (self.filter and self.filter[0] & 1 << 4 and self.filter[1] & 1 << 0x0E and self.events):
            raise TimeoutError("timed out")
        return self.events.pop(0)


def test_linux_puts_the_31_bytes_on_the_air_then_stops(red):
    controller = FakeController()
    linux.Radio(sock=controller).send(red, 1)
    assert [opcode for opcode, _ in controller.log] == [0x200A, 0x2006, 0x2008, 0x200A, 0x200A]
    parameters, data = controller.log[1][1], controller.log[2][1]
    assert parameters.hex() == "20002000" + "00" * 9 + "0700"
    assert data == bytes([31]) + fr.advert(red)
    assert [p for opcode, p in controller.log if opcode == 0x200A] == [b"\x00", b"\x01", b"\x00"]


def test_linux_reports_a_refusal_and_stops(red):
    controller = FakeController(refuse=0x2008)
    with pytest.raises(linux.RadioError, match="0x2008.*0x0c"):
        linux.Radio(sock=controller).send(red, 1)
    assert controller.log[-1] == (0x200A, b"\x00")


@pytest.fixture
def mac():
    if sys.platform != "darwin":
        pytest.skip("needs macOS")
    from bulbctl import mac
    return mac


class FakeManager:
    def __init__(self, delegate, error=None):
        self.delegate, self.error, self.log = delegate, error, []

    def startAdvertising_(self, advertisement):
        self.log.append(advertisement)
        self.delegate.peripheralManagerDidStartAdvertising_error_(self, self.error)

    def stopAdvertising(self):
        self.log.append("stop")


def fake_mac_radio(mac, error=None):
    radio = object.__new__(mac.Radio)                   # skips __init__, which opens the real Bluetooth
    radio.delegate = mac._Delegate.alloc().init()
    radio.manager = FakeManager(radio.delegate, error)
    return radio


def test_mac_asks_for_the_uuids_in_order(mac, red):
    radio = fake_mac_radio(mac)
    radio.send(red, 1)
    asked, stop = radio.manager.log
    (uuids,) = asked.values()
    assert fr.from_uuids([int(u.UUIDString(), 16) for u in uuids]) == red
    assert stop == "stop"


def test_mac_reports_a_refusal_and_stops(mac, red):
    from Foundation import NSError
    radio = fake_mac_radio(mac, NSError.errorWithDomain_code_userInfo_("test", 1, None))
    with pytest.raises(mac.RadioError, match="refused"):
        radio.send(red, 1)
    assert radio.manager.log[-1] == "stop"

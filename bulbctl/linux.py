"""Send a frame with a Linux PC's own radio, by talking to the Bluetooth controller directly (HCI).

Needs root, and the adapter up. Tested against a simulated controller only: no bulb has obeyed this
file yet.
"""
import socket
import struct
import time

from . import frame as fr

# Not every Python is built with these names. The values are the kernel's.
AF_BLUETOOTH = getattr(socket, "AF_BLUETOOTH", 31)
BTPROTO_HCI = getattr(socket, "BTPROTO_HCI", 1)
SOL_HCI = getattr(socket, "SOL_HCI", 0)
HCI_FILTER = getattr(socket, "HCI_FILTER", 2)

COMMAND, EVENT = 0x01, 0x04                            # first byte of a packet
COMMAND_COMPLETE, COMMAND_STATUS = 0x0E, 0x0F          # the two events that answer a command

SET_PARAMETERS, SET_DATA, ENABLE = 0x2006, 0x2008, 0x200A
INTERVAL = 0x0020                                      # x 0.625 ms = 20 ms


class RadioError(RuntimeError):
    pass


def command(opcode: int, parameters: bytes) -> bytes:
    return struct.pack("<BHB", COMMAND, opcode, len(parameters)) + parameters


def start_commands(frame: bytes) -> list[bytes]:
    data = fr.advert(frame)
    parameters = struct.pack(
        "<HHBBB6sBB",
        INTERVAL, INTERVAL,
        0x00,                                          # connectable and scannable, like the app's own
        0x00, 0x00, bytes(6),                          # our public address, no particular receiver
        0x07,                                          # the three advertising channels
        0x00,                                          # no filter
    )
    return [command(SET_PARAMETERS, parameters),
            command(SET_DATA, bytes([len(data)]) + data),
            command(ENABLE, b"\x01")]


STOP = command(ENABLE, b"\x00")


class Radio:
    def __init__(self, adapter: int = 0, sock=None):
        try:
            self.sock = sock or socket.socket(AF_BLUETOOTH, socket.SOCK_RAW, BTPROTO_HCI)
            # A new HCI socket hides every event. Without this line no answer ever arrives.
            events = 1 << COMMAND_COMPLETE | 1 << COMMAND_STATUS
            self.sock.setsockopt(SOL_HCI, HCI_FILTER, struct.pack("<IIIH2x", 1 << EVENT, events, 0, 0))
            self.sock.bind((adapter,))
            self.sock.settimeout(2)
        except OSError as e:
            raise RadioError(f"can't open the Bluetooth adapter hci{adapter} (root? adapter up?): {e}")

    def _ask(self, packet: bytes):
        """Send one command and wait until the controller says it is done."""
        opcode = packet[1:3]
        try:
            self.sock.send(packet)
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline:
                answer = self.sock.recv(260)
                if answer[:2] == bytes([EVENT, COMMAND_COMPLETE]) and answer[4:6] == opcode:
                    status = answer[6]
                elif answer[:2] == bytes([EVENT, COMMAND_STATUS]) and answer[5:7] == opcode:
                    status = answer[3]
                else:
                    continue                           # the answer to somebody else's command
                if status:
                    raise RadioError(f"the controller refused command 0x{opcode[1]:02x}{opcode[0]:02x} "
                                     f"(status 0x{status:02x})")
                return
        except OSError as e:
            raise RadioError(f"the controller did not answer: {e}")
        raise RadioError("the controller did not answer")

    def send(self, frame: bytes, ms: int):
        try:
            self._ask(STOP)
        except RadioError:
            pass                                       # nothing was running: some controllers complain
        try:
            for packet in start_commands(frame):
                self._ask(packet)
            time.sleep(ms / 1000)
        except BaseException:                          # Ctrl-C too: never leave it advertising
            self.sock.send(STOP)
            raise
        self._ask(STOP)

"""The 26-byte command frame, and how it hides in a list of service UUIDs. No Bluetooth here.

    offset  0       1-2   3-4   5-6     7     8      9-24                25
            header  from  to    number  type  check  encrypted command   check

A command always has the same 16 encrypted bytes. To send it again, only the number and the last
check change, so nothing has to be decrypted.
"""

SIZE = 26

# The sender computes the last check before a final XOR over the 16 encrypted bytes. This is the trace
# of that XOR in the CRC. It was the same on every captured frame, before and after a new pairing.
MASK_CRC = 0x8F


def crc8(data: bytes) -> int:
    """CRC-8, polynomial 0x07, starting from 0."""
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc << 1) ^ 0x07 if crc & 0x80 else crc << 1
            crc &= 0xFF
    return crc


def last_check(frame: bytes) -> int:
    """What byte 25 must be. The two low bits of the header are left out of the sum."""
    return crc8(bytes([frame[0] & 0xFC]) + frame[1:25]) ^ MASK_CRC


def is_valid(frame: bytes) -> bool:
    return len(frame) == SIZE and frame[25] == last_check(frame)


def network(frame: bytes) -> bytes:
    """Who speaks to whom: the short addresses of the sender and of the bulb."""
    return frame[1:5]


def number(frame: bytes) -> int:
    return int.from_bytes(frame[5:7], "big")


def secret(frame: bytes) -> bytes:
    """The encrypted command, the part that never changes."""
    return frame[9:25]


def with_number(frame: bytes, new: int) -> bytes:
    """The same command with another number.

    A CRC that starts from 0 is linear: crc(a XOR b) = crc(a) XOR crc(b). So the check is corrected
    with the CRC of the difference, without knowing how the rest was made.
    """
    if not 0 <= new <= 0xFFFF:
        raise ValueError(f"number {new} does not fit in 16 bits")
    new_bytes = new.to_bytes(2, "big")
    difference = bytes([frame[5] ^ new_bytes[0], frame[6] ^ new_bytes[1]])
    correction = crc8(bytes(5) + difference + bytes(18))
    return frame[:5] + new_bytes + frame[7:25] + bytes([frame[25] ^ correction])


def to_uuids(frame: bytes) -> list[int]:
    """The 13 "service UUIDs" that carry the frame. Bluetooth sends the low byte of each one first."""
    if len(frame) != SIZE:
        raise ValueError(f"a frame is {SIZE} bytes, got {len(frame)}")
    return [int.from_bytes(frame[i:i + 2], "little") for i in range(0, SIZE, 2)]


def from_uuids(uuids: list[int]) -> bytes:
    if len(uuids) != SIZE // 2:
        raise ValueError(f"a frame is {SIZE // 2} UUIDs, got {len(uuids)}")
    return b"".join(u.to_bytes(2, "little") for u in uuids)


def advert(frame: bytes, flags: int = 0x01) -> bytes:
    """The whole advertisement: 3 bytes of flags, then the frame as a "complete list of 16-bit UUIDs"."""
    if len(frame) != SIZE:
        raise ValueError(f"a frame is {SIZE} bytes, got {len(frame)}")
    return bytes([2, 0x01, flags]) + bytes([1 + SIZE, 0x03]) + frame

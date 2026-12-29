"""Write made_up.json: frames with a correct check that no bulb understands.

The 16 "encrypted" bytes are a hash of the command's name, and the network is c0de -> 0001. They have the
right shape for the tests, the dry run and the pictures, and mean nothing to any lamp.

    python examples/make_examples.py
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

from bulbctl import frame as fr  # noqa: E402

NAMES = ["on", "off", "red", "green", "blue", "warm_white"]


def made_up(name: str, number: int) -> bytes:
    noise = hashlib.sha256(f"made-up example: {name}".encode()).digest()
    body = (bytes([0x0B]) + bytes.fromhex("c0de0001") + number.to_bytes(2, "big")
            + bytes([0x05, noise[16]]) + noise[:16])
    return body + bytes([fr.last_check(body)])


def example_file() -> dict:
    commands = {name: made_up(name, 1 + i).hex() for i, name in enumerate(NAMES)}
    return {"example": True, "sn": 41, "commands": commands}


if __name__ == "__main__":
    (HERE / "made_up.json").write_text(json.dumps(example_file(), indent=2) + "\n")

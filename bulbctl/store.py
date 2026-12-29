"""learned.json: the commands learned from your own bulb, and the next number to use.

    {"sn": 42, "commands": {"red": "<52 hex digits>"}}

The bulb ignores a number that is not above the last one it accepted, so `sn` only goes up, also
when a send fails. Keep this file, and keep it private: whoever has it can command the bulb.
"""
import json
from pathlib import Path

from . import frame as fr


class Store:
    def __init__(self, path):
        self.path = Path(path)
        data = json.loads(self.path.read_text()) if self.path.exists() else {}
        self.next = data.get("sn", 1)
        self.example = data.get("example", False)      # made-up frames: shown, never sent
        self.commands = {name: bytes.fromhex(text) for name, text in data.get("commands", {}).items()}
        for name, frame in self.commands.items():
            if not fr.is_valid(frame):
                raise ValueError(f"{self.path}: the check of {name!r} is wrong")
        if len({fr.network(f) for f in self.commands.values()}) > 1:
            raise ValueError(f"{self.path}: commands from more than one network")

    @property
    def network(self):
        """The one network this file belongs to, or None before the first command."""
        return next((fr.network(f) for f in self.commands.values()), None)

    def save(self):
        data = {"sn": self.next, "commands": {name: f.hex() for name, f in self.commands.items()}}
        tmp = self.path.with_suffix(".tmp")            # a crash can't leave half a file
        tmp.write_text(json.dumps(data, indent=2) + "\n")
        tmp.replace(self.path)

    def not_the_example(self):
        if self.example:
            raise ValueError("this is the made-up example file: --dry-run shows it, nothing else")

    def peek(self, name: str) -> bytes:
        """The frame that would be sent now. Uses no number."""
        return fr.with_number(self.commands[name], self.next)

    def take(self, name: str) -> bytes:
        """The frame to send now. Its number is used up on disk before anything goes on the air."""
        self.not_the_example()
        frame = self.peek(name)
        self.next += 1
        self.save()
        return frame

    def add(self, name: str, frame: bytes):
        self.not_the_example()
        if not fr.is_valid(frame):
            raise ValueError("the check of this frame is wrong")
        if self.network not in (None, fr.network(frame)):
            raise ValueError("this frame is from another network than the commands in the file")
        self.commands[name] = frame
        self.next = max(self.next, fr.number(frame) + 1)
        self.save()

"""Learn a command by listening while you press the button in your own app.

A frame says nothing about its owner, and a neighbour's app is just as loud. So a frame is only kept
when it answers you, twice, and frames from any other network are neither kept nor shown.
"""
import asyncio

from . import frame as fr

BASE_UUID = "-0000-1000-8000-00805f9b34fb"             # a 16-bit UUID in full is 0000xxxx + this
QUIET, WAIT, SETTLE = 5, 60, 2                         # seconds


class NotLearned(RuntimeError):
    pass


def frame_in(service_uuids: list[str]):
    """The frame carried by this list of UUIDs, or None. A list in the wrong order fails the check."""
    if len(service_uuids) != 13:
        return None
    if not all(u.startswith("0000") and u.lower().endswith(BASE_UUID) for u in service_uuids):
        return None
    frame = fr.from_uuids([int(u[4:8], 16) for u in service_uuids])
    return frame if fr.is_valid(frame) else None


async def _collect(heard: asyncio.Queue, seconds: float) -> list[bytes]:
    """Every frame heard during this time."""
    frames, clock = [], asyncio.get_running_loop().time
    end = clock() + seconds
    while (left := end - clock()) > 0:
        try:
            frames.append(await asyncio.wait_for(heard.get(), left))
        except asyncio.TimeoutError:
            break
    return frames


async def learn(name, heard: asyncio.Queue, known=None, say=print, quiet=QUIET, wait=WAIT, settle=SETTLE):
    """Return the frame of `name`. `known` is the network of the commands learned before, if any."""
    say(f"Touch nothing for {quiet} s...")
    strangers = {fr.network(f) for f in await _collect(heard, quiet)}
    if known in strangers:
        raise NotLearned("your app is still sending: wait a little, then start again")
    clock = asyncio.get_running_loop().time
    last = -1

    async def press() -> bytes:
        """The newest frame after a press. One press can send several, and each is repeated on the air."""
        nonlocal known, last
        end = clock() + wait
        while (left := end - clock()) > 0:
            try:
                frames = [await asyncio.wait_for(heard.get(), left)]
            except asyncio.TimeoutError:
                break
            frames += await _collect(heard, settle)
            frames = [f for f in frames if fr.network(f) not in strangers and fr.number(f) > last]
            if known is None and len({fr.network(f) for f in frames}) > 1:
                raise NotLearned("two apps are talking at once, and nothing says which one is yours")
            frames = [f for f in frames if known in (None, fr.network(f))]
            if frames:
                newest = max(frames, key=fr.number)
                known, last = fr.network(newest), fr.number(newest)
                return newest
        raise NotLearned("nothing heard from your app")

    say(f"Press {name!r} in your app.")
    first = await press()
    say(f"Heard it. Now press another command, wait 3 s, then {name!r} again.")
    while True:
        again = await press()
        if fr.secret(again) == fr.secret(first):
            return again


async def listen(name, known=None) -> bytes:
    """The same, with the real radio."""
    from bleak import BleakScanner
    from bleak.exc import BleakError

    heard = asyncio.Queue()

    def on_advert(_device, data):
        if frame := frame_in(data.service_uuids):
            heard.put_nowait(frame)

    try:
        async with BleakScanner(on_advert):
            return await learn(name, heard, known)
    except BleakError as e:
        raise NotLearned(f"can't listen: {e}")

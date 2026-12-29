import asyncio

import pytest
from make_examples import made_up

from bulbctl import frame as fr
from bulbctl.learn import BASE_UUID, NotLearned, frame_in, learn


def full(uuids):
    return [f"0000{u:04x}{BASE_UUID}" for u in uuids]


def of_network(frame, network):
    changed = bytearray(frame)
    changed[1:5] = bytes.fromhex(network)
    changed[25] = fr.last_check(bytes(changed))
    return bytes(changed)


def run(script, known=None):
    """Play (time, frame) into the listener. Quiet until 0.1, then a press settles in 0.04 (x 3 seconds)."""
    async def play():
        heard, loop = asyncio.Queue(), asyncio.get_running_loop()
        for at, frame in script:
            loop.call_later(3 * at, heard.put_nowait, frame)
        return await learn("red", heard, known, say=lambda _: None, quiet=0.3, wait=1.2, settle=0.12)
    return asyncio.run(play())


def test_a_frame_is_rebuilt_from_its_uuids(red):
    assert frame_in(full(fr.to_uuids(red))) == red


def test_what_windows_sends_is_not_a_frame(red):
    """Sorted, with 0x180a added and one lost: what the phone heard on 12 October 2026."""
    uuids = fr.to_uuids(red)
    assert frame_in(full(sorted(uuids[:-1] + [0x180A]))) is None
    assert frame_in(full(sorted(uuids))) is None


def test_other_devices_are_ignored(red):
    assert frame_in([]) is None
    assert frame_in(["6e400001-b5a3-f393-e0a9-e50e24dcca9e"] * 13) is None


def test_the_same_command_twice_is_learned():
    script = [(0.15, made_up("red", 5)), (0.16, made_up("red", 5)),      # repeated on the air
              (0.25, made_up("blue", 6)), (0.35, made_up("red", 7))]
    assert run(script) == made_up("red", 7)


def test_the_newest_frame_of_a_press_counts():
    """The app's white button sends the level, then the colour temperature."""
    script = [(0.15, made_up("level", 5)), (0.16, made_up("white", 6)),
              (0.25, made_up("blue", 7)),
              (0.35, made_up("level", 8)), (0.36, made_up("white", 9))]
    assert run(script) == made_up("white", 9)


def test_one_press_is_not_enough():
    with pytest.raises(NotLearned):
        run([(0.15, made_up("red", 5)), (0.25, made_up("red", 5))])


def test_an_app_that_talks_on_its_own_is_not_yours():
    neighbour = [of_network(made_up("on", n), "aaaa0002") for n in (80, 81, 82)]
    with pytest.raises(NotLearned, match="nothing heard"):
        run([(0.05, neighbour[0]), (0.15, neighbour[1]), (0.25, neighbour[2])])


def test_two_apps_at_once_are_refused():
    with pytest.raises(NotLearned, match="two apps"):
        run([(0.15, made_up("red", 5)), (0.16, of_network(made_up("on", 80), "aaaa0002"))])


def test_after_the_first_command_only_your_network_counts():
    neighbour = [of_network(made_up("on", n), "aaaa0002") for n in (80, 81)]
    known = fr.network(made_up("red", 1))
    with pytest.raises(NotLearned):
        run([(0.15, neighbour[0]), (0.25, neighbour[1])], known)
    assert run([(0.15, neighbour[0]), (0.16, made_up("red", 5)), (0.25, neighbour[1]),
                (0.35, made_up("red", 6))], known) == made_up("red", 6)

# ble-bulb

A Bluetooth colour bulb that you command from a computer, without its phone app or the cloud. The bulb (a Tuya tBeacon)
accepts no connection. It only listens to short radio broadcasts, so the computer broadcasts the right 26 bytes.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="docs/img/device-dark-still.webp">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/device-light-still.webp">
  <source type="image/avif" media="(prefers-color-scheme: dark)" srcset="docs/img/device-dark.avif">
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/device-dark.webp">
  <source type="image/avif" srcset="docs/img/device-light.avif">
  <img src="docs/img/device-light.webp" width="100%" alt="3D animation. On a desk, a laptop and a lamp with a colour bulb. The laptop runs bulbctl send red, radio rings leave it, and when they reach the lamp the bulb lights the wall, the desk, a plant and a mug in red. The same happens with blue, then green. A panel shows the 26 bytes of each broadcast, numbered 41, 42 and 43.">
</picture>

<sub>An illustration with made-up bytes that no real bulb understands. My original tool did this with my bulb on 12 October
2026; the shorter version in this repository hasn't been tried on it yet.</sub>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/stack-dark.svg">
  <img src="docs/img/stack-light.svg" width="100%" alt="Main tools: Bluetooth LE, Python, macOS, Linux, Android">
</picture>

## How it works

When you press a button in the bulb's app, the phone broadcasts a frame for a moment and the bulb obeys if it recognises
it. `bulbctl learn` listens while you press, and keeps the frame. `bulbctl send` broadcasts it again later.

A plain copy wouldn't work, because each frame carries a number and the bulb ignores any number that isn't above the last
one it accepted. So two things change at every send: the number, and the check byte at the end.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/frame-dark.svg">
  <img src="docs/img/frame-light.svg" width="100%" alt="The 26 bytes of a made-up frame: header, from, to, number, type, check, 16 encrypted bytes, check. Each pair of bytes, swapped, is one service UUID. From one send to the next, only the number and the last check can change.">
</picture>

The command itself is encrypted, and I never decrypt it. "Red" always gives the same 16 bytes, so they can be repeated as
they were heard. The last byte is a CRC-8, which can be corrected from the difference between the old number and the new
one. That's [`with_number`](bulbctl/frame.py), a few lines of XOR.

## Getting the bytes on the air

The frame travels disguised as a list of 13 service UUIDs, the numbers a device normally uses to announce what it can do.
Most software doesn't care about the order of that list. Here a different order is a different message, and that is where
Windows failed: it sorted the list, dropped one UUID and added its own.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/radios-dark.svg">
  <img src="docs/img/radios-light.svg" width="100%" alt="The 13 UUIDs given to three systems, and what goes on the air. Windows: sorted, one lost, one of its own added. macOS: in order, the bulb obeyed. Android phone: in order, the bulb obeyed.">
</picture>

<sub>From my notes of 12 October 2026, drawn with the made-up frame. They don't say which UUID Windows lost; here it is the last.</sub>

An Android phone with a small relay app was the first sender that worked. macOS keeps the order too, so the Mac's own
radio is enough.

## Try it

No bulb needed: the example file is made up, and `--dry-run` prints the bytes without sending them.

```sh
pip install -e ".[test]"
bulbctl --file examples/made_up.json send red --dry-run
pytest
```

With your own bulb, already paired with its app, on a Mac:

```sh
bulbctl learn red      # asks you to press red in the app, then another command, then red again
bulbctl send red
```

Learn every command before the first `send`. After that the bulb expects higher numbers than the app's, and
ignores the app until a factory reset.

## What I tested

With the original tool, I sent 45 learned commands from the Mac to my bulb and checked each colour with a phone camera. The
camera's automatic exposure hid the brightness, so only the hue was checked. A phone listening to the Mac also
received the 26 bytes complete and in order. It missed one of the sends, and I don't know why.

The code here is a shorter rewrite, tested with simulated radios. The [Linux sender](bulbctl/linux.py) has only talked to a
simulated controller. The Android relay and the camera check aren't included. I have tried a single bulb, and another
model may use a different constant in its check. The bulb never replies, so the program can't tell you whether it obeyed.

## Only for your own bulb

This protocol allows replay: the number isn't protected by the encryption, so anyone in range who records a frame can send
it again with a higher number. Don't let a bulb like this control anything that matters. `learn` waits for your own presses
and never shows other people's frames, which avoids mistakes but isn't a lock. Keep `learned.json` private too (git
ignores it): whoever has it can command your bulb.

A personal project, not affiliated with Tuya. MIT licence.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/hero-dark.svg">
  <img src="docs/img/hero-light.svg" width="100%" alt="A shout nobody answers. A computer sends the command red, number 41, as a wave of 26 rings. The wave passes over a bulb and goes on. The bulb turns red and never replies. Then blue, number 42, and green, number 43.">
</picture>

# ble-bulb: a bulb that never accepts a connection

My Bluetooth bulb (Tuya tBeacon) can't be connected to. It listens to what is broadcast around it and
obeys the frames it recognises. `bulbctl` learns those frames from the bulb's own app, then sends
them from a computer's radio, without the app and without the cloud.

<sub>In the picture, each burst is one frame of a made-up example: 26 rings for 26 bytes, the thicker the
ring, the larger the byte.</sub>

## The hard part: the same bytes, three radios

A frame is disguised as a list of 13 service UUIDs, the numbers a device normally uses to announce what it
can do. For most software the order of that list means nothing. Here the order is the message.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/radios-dark.svg">
  <img src="docs/img/radios-light.svg" width="100%" alt="The 13 UUIDs given to three systems, and what goes on the air. Windows: sorted, one lost, one of its own added. macOS: in order, the bulb obeyed. Android phone: in order, the bulb obeyed.">
</picture>

<sub>Drawn with the made-up frame. The behaviour comes from my notes of 12 October 2026. They say Windows
lost one UUID, not which one: here it is the last.</sub>

- **Windows** refuses to broadcast a raw list. Asked to announce 13 services instead, it sorted them,
  dropped one and added its own `180a`. The frame was gone.
- **macOS** accepts a list of UUIDs and keeps its order. So the Mac's own radio is enough.
- **An Android phone**, with a small relay app, sent the frame intact too. It was the first way that worked.

## What ran on the real bulb, and what did not

| Where | What |
|---|---|
| **On the bulb**, 12 October 2026, with my original tool | 45 commands learned from the app, sent again from the Mac, and checked by the colour of the room in a phone camera. For red, blue, green the camera read hues of 3, 252 and 145 degrees |
| **On the air**, same day | a phone listening to the Mac received the 26 bytes, complete and in order |
| **This repository** | a shorter version of that tool, rewritten to be read. Its tests use simulated radios. It has not been tried on the bulb yet |
| **The Linux sender** | tested against a simulated controller only. Nothing in my notes shows a bulb obeying it |

**Stack:** Python · CoreBluetooth through PyObjC · HCI sockets on Linux · [`bleak`](https://github.com/hbldh/bleak)
to listen · `pytest` on GitHub Actions, Linux and macOS

## Anatomy of a frame

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/frame-dark.svg">
  <img src="docs/img/frame-light.svg" width="100%" alt="The 26 bytes of a made-up frame: header, from, to, number, type, check, 16 encrypted bytes, check. Each pair of bytes, swapped, is one service UUID. From one send to the next, only the number and the last check can change.">
</picture>

- **The command is encrypted, and stays encrypted.** A given command always has the same 16 bytes, so they
  are repeated as they were heard.
- **The number must go up.** The bulb ignores a frame whose number is not above the last one it accepted.
- **The check can be corrected without the key.** It is a CRC-8, which is linear: change the number, and the
  CRC of the difference says how to change the check. That is [`with_number`](bulbctl/frame.py), six lines.

Flags (3 bytes), a length, a type and the 26 bytes make 31: exactly what a classic advertisement can hold.

## Try it

No bulb needed: the example frames are made up, and `--dry-run` sends nothing.

```console
$ pip install -e ".[test]"
$ bulbctl --file examples/made_up.json send red --dry-run
number  41
frame   0b c0 de 00 01 00 29 05 f7 6a cf a4 c2 ca 7d 13 aa 9d 10 60 89 03 59 04 a3 81
uuids   c00b 00de 0001 0529 6af7 a4cf cac2 137d 9daa 6010 0389 0459 81a3
advert  02 01 01 1b 03 0b c0 de 00 01 00 29 05 f7 6a cf a4 c2 ca 7d 13 aa 9d 10 60 89 03 59 04 a3 81
$ pytest
```

With a bulb of this kind that is yours, already paired with its app:

```bash
bulbctl learn red      # asks you to press red in your app, twice
bulbctl send red
```

Learn every command you want before the first `send`. After it, the bulb expects higher numbers than the
app's, and ignores the app until a factory reset.

## Code

| Path | Role |
|---|---|
| `bulbctl/frame.py` | the frame: fields, check, new number, UUIDs. No Bluetooth |
| `bulbctl/store.py` | the learned commands and the next number, which never goes back |
| `bulbctl/learn.py` | listens, and keeps a frame only if it answers your presses |
| `bulbctl/mac.py` | sends with CoreBluetooth |
| `bulbctl/linux.py` | sends with raw HCI commands |
| `examples/` | made-up frames, and the script that makes them |
| `docs/img/draw.py` | draws the three pictures from the example frames |

## Limits

- **This protocol does not stop a replay.** The number is not protected by the encryption, so a frame that
  was heard once can be sent again with a higher number. Don't let such a bulb control anything that matters.
- **For your own bulb only.** `learn` shows no frame from elsewhere, keeps one only after two of your presses,
  and then stays on that network. That avoids mistakes; it is not a lock. `learned.json` is ignored by git:
  whoever has it can command your bulb.
- The bulb never replies, so the program can't know whether it obeyed.
- The camera's automatic exposure hid the brightness, so the dimmer versions of a colour were checked for hue
  only.
- One of the Mac's sends on 12 October was not seen by the listening phone. I don't know why.
- Tested with one bulb. The constant `8f` in the check was the same before and after a new pairing; another
  model may use another one.
- Left out: the Android relay app and the camera check, which are tied to my phone, and an ESP32 sender that
  never ran on a board.

Personal project, on my own hardware, not affiliated with Tuya. MIT licence.

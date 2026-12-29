"""Draw the three pictures of the README, dark and light.

    python docs/img/draw.py        (Python only, nothing to install)

Every byte, UUID and ring comes from examples/make_examples.py through bulbctl/frame.py.
"""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path += [str(HERE), str(HERE.parents[1]), str(HERE.parents[1] / "examples")]

from letters import ANSWERS, SHOUT  # noqa: E402
from make_examples import made_up  # noqa: E402

from bulbctl import frame as fr  # noqa: E402

THEMES = {
    "dark": dict(bg="#0B0D0E", panel="#121516", line="#262B2D", ink="#ECEAE4", muted="#8A9294",
                 signal="#FF6A3D", second="#7FB2C4", red="#F2323C", blue="#3E74FF", green="#2FBF6B", glow=".34"),
    "light": dict(bg="#F6F4EE", panel="#FFFFFF", line="#D9D5CA", ink="#15181A", muted="#666D70",
                  signal="#D9480F", second="#2F6F86", red="#F2323C", blue="#3E74FF", green="#2FBF6B", glow=".30"),
}
SENDS = [("red", 41), ("blue", 42), ("green", 43)]
LOOP = "12s linear -1.3s infinite"                     # starts with the first wave already on its way
FONT = "text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:22px;white-space:pre}"
STILL = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"


def n(value):
    return f"{round(value, 2):g}"


def text(x, y, words, fill, extra=""):
    return f'<text x="{n(x)}" y="{n(y)}" fill="{fill}" {extra}>{words}</text>'


def svg(height, title, css, body, c):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {height}" role="img" aria-labelledby="t">'
            f'<title id="t">{title}</title><style>{FONT}{css}{STILL}</style>'
            f'<rect width="1200" height="{height}" rx="18" fill="{c["bg"]}"/>{body}</svg>\n')


def turns(name, start, fade=1.0):
    """Keyframes: three states share a 12 s loop, each shown 4 s from `start` (seconds)."""
    a, b = start / 12 * 100, (start + 4) / 12 * 100
    if b <= 100:
        return (f"@keyframes {name}{{0%,{n(a)}%{{opacity:0}}{n(a + fade)}%,{n(b)}%{{opacity:1}}"
                f"{n(b + fade) if b + fade < 100 else 100}%,to{{opacity:0}}}}")
    b -= 100                                            # this one goes over the end of the loop
    return (f"@keyframes {name}{{0%,{n(b)}%{{opacity:1}}{n(b + fade)}%,{n(a)}%{{opacity:0}}"
            f"{n(a + fade)}%,to{{opacity:1}}}}")


def hero(c):
    """One frame = one burst of 26 rings, one per byte. The bulb changes when the last ring has passed."""
    ox, oy, bx, by = 172, 414, 990, 392
    far, travel, gap = 1250, 3.4, 9                     # last radius, seconds to reach it, space between rings
    css = (f"@keyframes ring{{0%{{transform:scale(.02);opacity:0}}1.5%{{opacity:1}}"
           f"{n(travel / 12 * 100)}%{{transform:scale(1);opacity:.3}}"
           f"{n(travel / 12 * 100 + .1)}%,to{{transform:scale(1);opacity:0}}}}"
           ".r circle{fill:none;animation:ring 12s linear infinite}")
    rings = ""
    for burst, (name, number) in enumerate(SENDS):
        for i, byte in enumerate(made_up(name, number)):
            delay = burst * 4 + i * gap / far * travel - 13.3
            rest = f"transform:scale({n((700 - i * gap) / far)})" if burst == 0 else "opacity:0;transform:scale(1)"
            rings += (f'<circle r="{far}" stroke-width="{n(2.6 + byte / 255 * 7)}" '
                      f'style="{rest};animation-delay:{n(delay)}s"/>')
    body = (f'<defs><linearGradient id="f" x2="0" y2="1"><stop offset=".385" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".50" stop-color="#fff"/><stop offset=".76" stop-color="#fff"/>'
            f'<stop offset=".845" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="1200" height="640">'
            f'<rect width="1200" height="640" fill="url(#f)"/></mask>')
    for name, _ in SENDS:
        body += (f'<radialGradient id="{name}"><stop offset=".2" stop-color="{c[name]}" stop-opacity="{c["glow"]}"/>'
                 f'<stop offset="1" stop-color="{c[name]}" stop-opacity="0"/></radialGradient>')
    body += "</defs>"
    hit = (bx - ox) / far * travel + 25 * gap / far * travel
    glass = "M-30 62C-30 40 -66 24 -66 -14A66 66 0 1 1 66 -14C66 24 30 40 30 62Z"
    lights, labels = "", ""
    for i, (name, number) in enumerate(SENDS):
        css += turns(f"l{i}", (i * 4 + hit) % 12, 3) + turns(f"s{i}", i * 4)
        off = "" if i == 0 else "opacity:0;"
        lights += (f'<g style="{off}animation:l{i} {LOOP}"><circle r="215" fill="url(#{name})"/>'
                   f'<path d="{glass}" fill="{c[name]}"/></g>')
        labels += (f'<g style="{off}animation:s{i} {LOOP}">'
                   + text(52, 562, f"send {name}", c["signal"]) + text(52, 594, f"number {number}", c["muted"]) + "</g>")
    body += (f'<path transform="translate(52 126)" fill="{c["ink"]}" d="{SHOUT}"/>'
             f'<path transform="translate(52 222)" fill="{c["ink"]}" d="{ANSWERS}"/>'
             f'<g mask="url(#m)"><g class="r" transform="translate({ox} {oy})" stroke="{c["signal"]}">{rings}</g></g>'
             # the computer
             f'<g transform="translate({ox} {oy})" stroke="{c["ink"]}" stroke-width="3" stroke-linejoin="round" '
             f'stroke-linecap="round" fill="{c["bg"]}"><rect x="-78" y="-54" width="156" height="104" rx="9"/>'
             f'<path d="M-104 66H104L92 50H-92Z"/><circle r="8" fill="{c["signal"]}" stroke="none"/></g>'
             # the bulb
             f'<g transform="translate({bx} {by})"><path d="{glass}" fill="{c["panel"]}"/>{lights}'
             f'<g fill="none" stroke="{c["ink"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
             f'<path d="{glass}"/><path d="M-26 78H26M-26 92H26M-14 106H14"/></g></g>'
             + labels + text(600, 562, "26 bytes, for anyone in range", c["muted"], 'text-anchor="middle"')
             + text(600, 594, "no connection, no reply", c["muted"], 'text-anchor="middle"')
             + text(bx, 562, "the bulb", c["muted"], 'text-anchor="middle"'))
    return svg(640, "A shout nobody answers. A computer broadcasts a frame, the wave passes over a bulb, "
                    "and the bulb changes colour without ever replying.", css, body, c)


FIELDS = [(0, 1, "head", "ink"), (1, 3, "from", "ink"), (3, 5, "to", "ink"), (5, 7, "number", "signal"),
          (7, 8, "type", "ink"), (8, 9, "check", "ink"), (9, 14, "the command, encrypted", "second"),
          (14, 25, "same 16 bytes every time", "second"), (25, 26, "check", "signal")]


def anatomy(c):
    """The 26 bytes, how pairs become UUIDs, and what changes from one send to the next."""
    cell, left = 78, 54
    frames = [made_up("red", number) for _, number in SENDS]
    colour = {i: c[col] for a, b, _, col in FIELDS for i in range(a, b)}

    def place(i):
        return (left + (i % 14) * cell, 132 if i < 14 else 384)

    css = "".join(turns(f"s{i}", i * 4) for i in range(3)) + ".b{font-size:30px;text-anchor:middle}.k{font-size:20px}"
    body = text(left, 58, "one command, 26 bytes", c["ink"], 'style="font-size:24px"')
    body += text(1146, 58, "made-up example", c["muted"], 'text-anchor="end"')
    for a, b, label, col in FIELDS:
        x, y = place(a)
        width = (b - a) * cell
        body += text(x + 3, y - 14, label, c[col] if col != "ink" else c["muted"], 'class="k"')
        body += (f'<rect x="{x + 3}" y="{y}" width="{width - 6}" height="62" rx="7" fill="{c["panel"]}" '
                 f'stroke="{c[col] if col != "ink" else c["line"]}" stroke-width="2"/>')
    changing = {5, 6, 25}
    layers = ["", "", ""]
    for i in range(26):
        x, y = place(i)
        for k, frame in enumerate(frames if i in changing else frames[:1]):
            mark = text(x + cell / 2, y + 42, f"{frame[i]:02x}", colour[i], 'class="b"')
            if i in changing:
                layers[k] += mark
            else:
                body += mark
    for k in range(13):
        x, y = place(2 * k)
        mid = x + cell
        # the two bytes swap places: Bluetooth sends the low byte of a UUID first
        for i, side in ((2 * k, 19), (2 * k + 1, -19)):
            start = x + cell / 2 + (i % 2) * cell
            body += (f'<path d="M{n(start)} {y + 66}C{n(start)} {y + 92} {n(mid + side)} {y + 84} {n(mid + side)} '
                     f'{y + 112}" fill="none" stroke="{colour[i] if i in changing else c["muted"]}" stroke-width="2" '
                     f'opacity="{1 if i in changing else .55}"/>')
        for i, side in ((2 * k, 19), (2 * k + 1, -19)):
            for j, frame in enumerate(frames if i in changing else frames[:1]):
                mark = text(mid + side, y + 142, f"{frame[i]:02x}", colour[i], 'class="b"')
                if i in changing:
                    layers[j] += mark
                else:
                    body += mark
        body += f'<path d="M{mid - 46} {y + 156}H{mid + 46}" stroke="{c["line"]}" stroke-width="2"/>'
    for i, layer in enumerate(layers):
        body += f'<g style="{"" if i == 0 else "opacity:0;"}animation:s{i} {LOOP}">{layer}</g>'
    body += text(left, 594, "sent as 13 service UUIDs, each pair swapped", c["muted"])
    body += text(left, 628, "next send: only the orange bytes can change", c["signal"])
    return svg(662, "A 26-byte frame in fields: header, from, to, number, type, check, 16 encrypted bytes, check. "
                    "Each pair of bytes becomes one 16-bit service UUID, 13 in all. From one send to the next only the "
                    "number and the last check change.", css, body, c)


def radios(c):
    """The 13 UUIDs as given to each system (top) and as heard on the air (bottom)."""
    uuids = fr.to_uuids(made_up("red", 41))
    kept = uuids[:-1]                                   # the notes say one was lost, not which: here the last
    windows = sorted(kept + [0x180A])
    top, bottom, step = 176, 440, 24
    css = (".n{font-size:15.5px;text-anchor:middle}.h{font-size:30px}"
           "@keyframes go{0%{transform:var(--from);opacity:0}4%{transform:var(--from);opacity:1}"
           "50%,92%{transform:none;opacity:1}to{transform:none;opacity:0}}"
           ".d{animation:go 9s cubic-bezier(.45,0,.3,1) infinite}")
    body = ""
    for column, (name, lines) in enumerate([
            ("Windows", ("sorted, one lost,", "one of its own added")),
            ("macOS", ("in order", "the bulb obeyed")),
            ("Android phone", ("in order", "the bulb obeyed"))]):
        x0, broken = 58 + column * 399, column == 0
        ink = c["muted"] if broken else c["signal"]
        body += text(x0 - 4, 76, name, c["ink"], 'class="h"')
        threads, dots = "", ""
        for i, uuid in enumerate(uuids):
            x = x0 + i * step
            body += text(x, top - 18, i + 1, c["muted"], 'class="n"')
            if broken and uuid not in kept:
                end, low = x, (top + bottom) / 2 - 30
                body += (f'<path d="M{n(end - 8)} {n(low - 8)}l16 16m0 -16l-16 16" stroke="{c["ink"]}" stroke-width="3" '
                         f'stroke-linecap="round"/>')
                threads += f'<path d="M{n(x)} {top}V{n(low - 14)}" opacity=".7"/>'
                continue
            end = x0 + (windows.index(uuid) if broken else i) * step
            threads += f'<path d="M{n(x)} {top}L{n(end)} {bottom}" opacity="{.7 if broken else .5}"/>'
            body += text(end, bottom + 32, i + 1, c["ink"], 'class="n"')
            dots += (f'<circle class="d" cx="{n(end)}" cy="{bottom}" r="5.5" '
                     f'style="--from:translate({n(x - end)}px,{top - bottom}px);animation-delay:{n(i * .07 - 2.2)}s"/>')
        if broken:
            end = x0 + windows.index(0x180A) * step
            body += (f'<rect x="{n(end - 6)}" y="{bottom - 6}" width="12" height="12" fill="{c["second"]}"/>'
                     + text(end, bottom + 32, "+", c["second"], 'class="n" style="font-size:24px"'))
        body += (f'<g stroke="{ink}" stroke-width="2" fill="none">{threads}</g><g fill="{ink}">{dots}</g>')
        body += text(x0 - 4, 532, lines[0], c["ink"]) + text(x0 - 4, 564, lines[1], c["muted"])
    return svg(606, "The same 13 UUIDs given to three systems. Windows sorts them, loses one and adds one of its own. "
                    "macOS and an Android phone keep them in order, and the bulb obeys.", css, body, c)


if __name__ == "__main__":
    for theme, colours in THEMES.items():
        for name, draw in (("hero", hero), ("frame", anatomy), ("radios", radios)):
            (HERE / f"{name}-{theme}.svg").write_text(draw(colours))

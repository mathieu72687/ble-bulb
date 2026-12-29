"""bulbctl list | send NAME [--dry-run] | learn NAME"""
import argparse
import asyncio
import sys

from . import frame as fr
from .store import Store


def open_radio():
    """The sender for this computer."""
    if sys.platform == "darwin":
        from . import mac as radio
    elif sys.platform == "linux":
        from . import linux as radio
    else:
        raise RuntimeError("only macOS and Linux can send: Windows does not keep the frame in order")
    return radio.Radio()


def show(frame: bytes):
    print("number ", fr.number(frame))
    print("frame  ", frame.hex(" "))
    print("uuids  ", " ".join(f"{u:04x}" for u in fr.to_uuids(frame)))
    print("advert ", fr.advert(frame).hex(" "))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="bulbctl", description="Command a bulb that never connects.")
    parser.add_argument("--file", default="learned.json", help="learned commands (default: learned.json)")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="show the learned commands")
    send = actions.add_parser("send", help="broadcast a learned command")
    send.add_argument("name")
    send.add_argument("--dry-run", action="store_true", help="print the bytes, send nothing, use no number")
    send.add_argument("--ms", type=int, default=1500, help="how long to repeat it (default: 1500)")
    learn = actions.add_parser("learn", help="learn a command from your own app")
    learn.add_argument("name")
    args = parser.parse_args(argv)

    try:
        store = Store(args.file)
        if args.action == "list":
            print(" ".join(store.commands) or "nothing learned yet", f"(next number: {store.next})")
        elif args.action == "learn":
            from .learn import listen
            store.not_the_example()
            store.add(args.name, asyncio.run(listen(args.name, store.network)))
            print(f"learned {args.name!r}")
        elif args.name not in store.commands:
            raise ValueError(f"unknown command {args.name!r}. Learned: {' '.join(store.commands) or 'none'}")
        elif args.dry_run:
            show(store.peek(args.name))
        else:
            store.not_the_example()
            radio = open_radio()                       # before a number is used
            frame = store.take(args.name)
            radio.send(frame, args.ms)
            print(f"sent {args.name}, number {fr.number(frame)}. The bulb never answers: look at it.")
    except (ValueError, RuntimeError, ImportError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

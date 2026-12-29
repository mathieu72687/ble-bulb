"""Send a frame with the Mac's own radio, through CoreBluetooth.

CoreBluetooth gives no access to raw advertisements, but it accepts a list of service UUIDs, and it
puts them on the air in the order given. macOS chooses the flags itself (0x1a; the bulb accepts it).
"""
import threading
import time

import objc
from CoreBluetooth import (CBAdvertisementDataServiceUUIDsKey, CBManagerStatePoweredOn,
                           CBPeripheralManager, CBUUID)
from Foundation import NSObject
from libdispatch import DISPATCH_QUEUE_SERIAL, dispatch_queue_create

from . import frame as fr

STATES = {
    None: "not answering",
    2: "not able to advertise on this Mac",
    3: "not allowed: System Settings > Privacy & Security > Bluetooth, allow your terminal",
    4: "off",
}


class RadioError(RuntimeError):
    pass


def advertisement(frame: bytes) -> dict:
    """What CoreBluetooth is asked to advertise."""
    return {CBAdvertisementDataServiceUUIDsKey:
            [CBUUID.UUIDWithString_(f"{uuid:04X}") for uuid in fr.to_uuids(frame)]}


class _Delegate(NSObject, protocols=[objc.protocolNamed("CBPeripheralManagerDelegate")]):
    """CoreBluetooth answers here, on its own queue. The main thread waits on the two events."""

    def init(self):
        self = objc.super(_Delegate, self).init()
        self.state, self.error = None, None
        self.ready, self.started = threading.Event(), threading.Event()
        return self

    def peripheralManagerDidUpdateState_(self, manager):
        self.state = manager.state()
        if self.state not in (0, 1):                   # 0 unknown, 1 resetting: wait for a real answer
            self.ready.set()

    def peripheralManagerDidStartAdvertising_error_(self, manager, error):
        self.error = None if error is None else str(error.localizedDescription())
        self.started.set()


class Radio:
    """Opening it checks that Bluetooth works, so a setup problem never costs a number."""

    def __init__(self):
        self.delegate = _Delegate.alloc().init()
        queue = dispatch_queue_create(b"bulbctl", DISPATCH_QUEUE_SERIAL)
        self.manager = CBPeripheralManager.alloc().initWithDelegate_queue_(self.delegate, queue)
        self.delegate.ready.wait(5)
        state = self.delegate.state
        if state != CBManagerStatePoweredOn:
            raise RadioError(f"Bluetooth is {STATES.get(state, f'in state {state}')}")

    def send(self, frame: bytes, ms: int):
        self.delegate.started.clear()
        self.manager.startAdvertising_(advertisement(frame))
        try:
            if not self.delegate.started.wait(3):
                raise RadioError("macOS never confirmed the advertisement")
            if self.delegate.error:
                raise RadioError(f"macOS refused the advertisement: {self.delegate.error}")
            time.sleep(ms / 1000)
        finally:
            self.manager.stopAdvertising()

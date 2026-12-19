from pathlib import Path

from plcsim.plants import HoistCabin
from plcsim.st import Program

PLC = Path(__file__).resolve().parent.parent / "plc"
SCAN_MS = 10


class HoistBench:
    """hoist.st connected to the cabin model, one scan every 10 ms."""

    def __init__(self, start_floor=0):
        self.plc = Program(PLC / "hoist.st")
        self.cabin = HoistCabin(position=float(start_floor))
        self.both_outputs_scans = 0

    def run(self, seconds, **calls):
        buttons = {k: calls.get(k, False) for k in ("ae0", "ae1", "ae2")}
        for _ in range(round(seconds * 1000 / SCAN_MS)):
            out = self.plc.scan(SCAN_MS, **self.cabin.sensors(), **buttons)
            if out["CM"] and out["CD"]:
                self.both_outputs_scans += 1
            self.cabin.step(out["CM"], out["CD"], SCAN_MS / 1000)
        return out

    def call(self, floor, press_s=0.1, wait_s=6.0):
        self.run(press_s, **{f"ae{floor}": True})
        return self.run(wait_s)

    @property
    def floor(self):
        return round(self.cabin.position)

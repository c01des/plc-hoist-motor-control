"""Simple plant models used to test the PLC programs in closed loop.

These models are written for this repository. They are not models of the
real lab equipment: speeds and sensor widths are simulation choices.
"""
from dataclasses import dataclass, field


@dataclass
class HoistCabin:
    """Cabin between floors 0 and 2. Position is in floors (0.0 to 2.0)."""

    position: float = 0.0
    speed_floors_per_s: float = 0.5   # simulation choice
    sensor_half_width: float = 0.02   # floor sensor is TRUE within +/- this distance
    overtravel: list = field(default_factory=list)

    def sensors(self):
        return {f"e{k}": abs(self.position - k) <= self.sensor_half_width for k in range(3)}

    def step(self, up, down, dt_s):
        if up and down:
            raise AssertionError("CM and CD are both TRUE")
        if up:
            self.position += self.speed_floors_per_s * dt_s
        elif down:
            self.position -= self.speed_floors_per_s * dt_s
        if self.position > 2.0 + self.sensor_half_width or self.position < -self.sensor_half_width:
            self.overtravel.append(self.position)


@dataclass
class ReversingStarter:
    """Two contactors on one motor. Records any instant with both closed."""

    short_circuit_scans: int = 0

    def step(self, km1, km2):
        if km1 and km2:
            self.short_circuit_scans += 1
        return 1 if km1 else (-1 if km2 else 0)

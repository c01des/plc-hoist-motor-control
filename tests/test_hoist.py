"""hoist.st (TP1 Grafcet) in closed loop with the cabin model."""
import random

import pytest

from helpers import HoistBench


def test_start_up_goes_to_waiting_step():
    bench = HoistBench(start_floor=0)
    bench.run(0.05)
    assert bench.plc.active_steps() == ["X2"]


@pytest.mark.parametrize("start, target, direction", [
    (0, 1, "CM"), (0, 2, "CM"), (1, 2, "CM"),
    (2, 1, "CD"), (2, 0, "CD"), (1, 0, "CD"),
])
def test_cabin_goes_to_called_floor(start, target, direction):
    bench = HoistBench(start_floor=start)
    bench.run(0.05)
    out = bench.run(0.1, **{f"ae{target}": True})
    assert out[direction] is True
    bench.run(6.0)
    assert bench.floor == target
    assert bench.plc.active_steps() == ["X2"]  # back to waiting via X7 and X1
    assert not bench.cabin.overtravel


def test_call_to_current_floor_does_nothing():
    for floor in range(3):
        bench = HoistBench(start_floor=floor)
        bench.run(0.05)
        out = bench.run(1.0, **{f"ae{floor}": True})
        assert not out["CM"] and not out["CD"]
        assert bench.plc.active_steps() == ["X2"]


def test_two_calls_at_once_are_ignored():
    bench = HoistBench(start_floor=0)
    bench.run(0.05)
    out = bench.run(1.0, ae1=True, ae2=True)
    assert not out["CM"] and not out["CD"]


def test_call_during_travel_is_not_stored():
    bench = HoistBench(start_floor=0)
    bench.run(0.05)
    bench.run(0.1, ae2=True)
    bench.run(1.0, ae0=True)   # pressed while going up
    bench.run(6.0)
    assert bench.floor == 2    # the call to floor 0 was lost


def test_cabin_between_floors_at_start_up_waits():
    bench = HoistBench(start_floor=0)
    bench.cabin.position = 0.5   # no floor sensor active
    out = bench.run(1.0, ae2=True)
    assert bench.plc.active_steps() == ["X1"]
    assert not out["CM"] and not out["CD"]


def test_random_operation_is_safe():
    rng = random.Random(2025)
    bench = HoistBench(start_floor=0)
    for _ in range(300):
        buttons = {f"ae{k}": rng.random() < 0.15 for k in range(3)}
        bench.run(rng.choice([0.05, 0.2, 1.0]), **buttons)
        assert len(bench.plc.active_steps()) == 1
    assert bench.both_outputs_scans == 0
    assert not bench.cabin.overtravel

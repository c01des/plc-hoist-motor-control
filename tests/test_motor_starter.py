"""motor_starter.st and motor_starter_timed.st (TP2 Grafcets)."""
import random

import pytest

from helpers import PLC
from plcsim.plants import ReversingStarter
from plcsim.st import Program

BOTH = ["motor_starter.st", "motor_starter_timed.st"]


def press(prog, seconds=0.1, **buttons):
    out = None
    for _ in range(round(seconds * 100)):
        out = prog.scan(10, **{k: buttons.get(k, False) for k in ("S0", "S1", "S2")})
    return out


@pytest.mark.parametrize("name", BOTH)
def test_start_direction_1_and_hold(name):
    prog = Program(PLC / name)
    out = press(prog, S1=True)
    assert out == {"KM1": True, "KM2": False, "VS1": True, "VS2": False}
    assert press(prog, 1.0)["KM1"] is True   # stays on after the button is released


@pytest.mark.parametrize("name", BOTH)
def test_start_direction_2(name):
    prog = Program(PLC / name)
    assert press(prog, S2=True) == {"KM1": False, "KM2": True, "VS1": False, "VS2": True}


@pytest.mark.parametrize("name", BOTH)
def test_stop_has_priority(name):
    prog = Program(PLC / name)
    out = press(prog, S0=True, S1=True)
    assert not out["KM1"] and not out["KM2"]
    press(prog, S1=True)
    out = press(prog, S0=True, S1=True)
    assert not out["KM1"]


@pytest.mark.parametrize("name", BOTH)
def test_both_start_buttons_together_do_nothing(name):
    prog = Program(PLC / name)
    out = press(prog, S1=True, S2=True)
    assert not out["KM1"] and not out["KM2"]


@pytest.mark.parametrize("name", BOTH)
def test_direct_reversal_is_blocked(name):
    prog = Program(PLC / name)
    press(prog, S1=True)
    out = press(prog, 0.5, S2=True)
    assert out["KM1"] is True and out["KM2"] is False


def test_operation_1_restarts_right_after_stop():
    prog = Program(PLC / "motor_starter.st")
    press(prog, S1=True)
    press(prog, S0=True)
    assert press(prog, S2=True)["KM2"] is True


def test_operation_2_waits_5_seconds_after_stop():
    prog = Program(PLC / "motor_starter_timed.st")
    press(prog, S1=True)
    press(prog, 0.05, S0=True)                 # stop at t = 0
    assert press(prog, 4.8, S2=True)["KM2"] is False   # still in X3 before 5 s
    assert prog.active_steps() == ["X3"]
    press(prog, 0.3)                            # 5 s have passed
    assert prog.active_steps() == ["X0"]
    assert press(prog, S2=True)["KM2"] is True


@pytest.mark.parametrize("name", BOTH)
def test_random_buttons_never_close_both_contactors(name):
    rng = random.Random(7)
    prog = Program(PLC / name)
    starter = ReversingStarter()
    for _ in range(3000):
        out = prog.scan(10, S0=rng.random() < 0.1, S1=rng.random() < 0.3, S2=rng.random() < 0.3)
        starter.step(out["KM1"], out["KM2"])
        assert out["VS1"] == out["KM1"] and out["VS2"] == out["KM2"]
        assert len(prog.active_steps()) == 1
    assert starter.short_circuit_scans == 0

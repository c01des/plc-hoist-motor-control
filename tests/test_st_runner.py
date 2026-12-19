"""The Structured Text runner itself."""
import pytest

from plcsim.st import Program


def write(tmp_path, body, decl="VAR_INPUT a, b : BOOL; END_VAR VAR_OUTPUT y : BOOL; END_VAR"):
    p = tmp_path / "t.st"
    p.write_text(f"PROGRAM T {decl}\n{body}\nEND_PROGRAM", encoding="utf-8")
    return Program(p)


def test_boolean_operators_and_precedence(tmp_path):
    prog = write(tmp_path, "y := NOT a AND b OR a AND NOT b;")  # XOR written with AND / OR
    for a in (False, True):
        for b in (False, True):
            assert prog.scan(a=a, b=b)["y"] == (a != b)


def test_if_elsif_else(tmp_path):
    prog = write(tmp_path, "IF a THEN y := TRUE; ELSIF b THEN y := FALSE; ELSE y := y; END_IF;")
    assert prog.scan(a=True, b=False)["y"] is True
    assert prog.scan(a=False, b=False)["y"] is True   # ELSE keeps the value
    assert prog.scan(a=False, b=True)["y"] is False


def test_initial_values(tmp_path):
    prog = write(tmp_path, "y := x;", decl="VAR_OUTPUT y : BOOL; END_VAR VAR x : BOOL := TRUE; END_VAR")
    assert prog.scan()["y"] is True


def test_ton_timer(tmp_path):
    prog = write(tmp_path, "t(IN := a, PT := T#500MS); y := t.Q;",
                 decl="VAR_INPUT a : BOOL; END_VAR VAR_OUTPUT y : BOOL; END_VAR VAR t : TON; END_VAR")
    outs = [prog.scan(100, a=True)["y"] for _ in range(6)]
    assert outs == [False, False, False, False, True, True]  # TRUE after 500 ms
    assert prog.scan(100, a=False)["y"] is False              # reset when IN falls


def test_unsupported_syntax_is_rejected(tmp_path):
    with pytest.raises(SyntaxError):
        write(tmp_path, "y := a + b;")
    with pytest.raises(SyntaxError):
        write(tmp_path, "FOR i := 1 TO 3 DO y := a; END_FOR;")


def test_unknown_input_is_rejected(tmp_path):
    prog = write(tmp_path, "y := a;")
    with pytest.raises(KeyError):
        prog.scan(c=True)

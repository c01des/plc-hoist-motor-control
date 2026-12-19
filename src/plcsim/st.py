"""Minimal Structured Text (IEC 61131-3) runner for the subset used in plc/*.st.

Supported: one PROGRAM, VAR / VAR_INPUT / VAR_OUTPUT blocks with BOOL, TIME
and TON variables, := assignments, IF / ELSIF / ELSE / END_IF, AND, OR, XOR,
NOT, =, <>, parentheses, TRUE / FALSE, T#..S / T#..MS literals, TON calls
with IN and PT, and (* comments *).

The program is translated to Python once and run once per PLC scan, like a
cyclic organisation block (OB1). Anything outside this subset raises an error,
so the .st files cannot silently use a feature the runner does not model.
"""
import re
from pathlib import Path

KEYWORDS = {"IF", "THEN", "ELSIF", "ELSE", "END_IF", "AND", "OR", "XOR", "NOT", "TRUE", "FALSE"}
TOKEN = re.compile(r"\s*(?:(T#\d+(?:MS|S))|([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?)|(:=|<>|[();,=]))", re.I)


class TON:
    """IEC on-delay timer. Q goes TRUE when IN has been TRUE for PT milliseconds."""

    def __init__(self):
        self.IN = False
        self.PT = 0
        self.Q = False
        self.ET = 0
        self._clock = None

    def __call__(self, IN, PT):
        self.IN, self.PT = bool(IN), int(PT)
        if self.IN:
            self.ET = min(self.ET + self._clock.dt_ms, self.PT)
        else:
            self.ET = 0
        self.Q = self.IN and self.ET >= self.PT


class _Clock:
    dt_ms = 0


def _time_ms(lit):
    m = re.fullmatch(r"T#(\d+)(MS|S)", lit, re.I)
    value, unit = int(m.group(1)), m.group(2).upper()
    return value if unit == "MS" else value * 1000


def _strip_comments(text):
    return re.sub(r"\(\*.*?\*\)", " ", text, flags=re.S)


def _tokenize(text):
    pos, out = 0, []
    text = text.strip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise SyntaxError(f"unsupported ST text near: {text[pos:pos + 30]!r}")
        out.append(m.group(m.lastindex))
        pos = m.end()
        while pos < len(text) and text[pos].isspace():
            pos += 1
    return out


def _expr(tokens, fb_names):
    """Translate an ST expression (list of tokens) to Python."""
    out = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        u = t.upper()
        if u == "AND":
            out.append(" and ")
        elif u == "OR":
            out.append(" or ")
        elif u == "XOR":
            out.append(" != ")
        elif u == "NOT":
            out.append(" not ")
        elif u == "TRUE":
            out.append("True")
        elif u == "FALSE":
            out.append("False")
        elif u.startswith("T#"):
            out.append(str(_time_ms(t)))
        elif t == "=":
            out.append(" == ")
        elif t == "<>":
            out.append(" != ")
        elif t in "()":
            out.append(t)
        elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_]+)?", t):
            base = t.split(".")[0]
            if "." in t and base not in fb_names:
                raise SyntaxError(f"member access on a non function block: {t}")
            out.append(t)
        else:
            raise SyntaxError(f"unsupported token in expression: {t}")
        i += 1
    return "(" + "".join(out) + ")"


def _parse_vars(decl_text):
    """Return {name: (kind, type, init)} from the VAR blocks."""
    variables = {}
    for kind, body in re.findall(r"\b(VAR_INPUT|VAR_OUTPUT|VAR)\b(.*?)\bEND_VAR\b", decl_text, re.S):
        for stmt in body.split(";"):
            stmt = stmt.strip()
            if not stmt:
                continue
            m = re.fullmatch(r"([\w\s,]+):\s*(\w+)\s*(?::=\s*(\S+))?", stmt)
            if not m:
                raise SyntaxError(f"unsupported declaration: {stmt}")
            names = [n.strip() for n in m.group(1).split(",")]
            vtype = m.group(2).upper()
            init = m.group(3)
            if vtype not in {"BOOL", "TIME", "TON"}:
                raise SyntaxError(f"unsupported type {vtype}")
            for n in names:
                variables[n] = (kind, vtype, init)
    return variables


def _translate_body(tokens, fb_names):
    lines, indent, stmt = [], 0, []

    def flush():
        if not stmt:
            return
        if len(stmt) >= 2 and stmt[1] == ":=":
            lines.append("    " * indent + f"{stmt[0]} = {_expr(stmt[2:], fb_names)}")
        elif stmt[0] in fb_names and stmt[1] == "(" and stmt[-1] == ")":
            args, cur = [], []
            for t in stmt[2:-1]:
                if t == ",":
                    args.append(cur)
                    cur = []
                else:
                    cur.append(t)
            args.append(cur)
            parts = [f"{a[0]}={_expr(a[2:], fb_names)}" for a in args if a]
            lines.append("    " * indent + f"{stmt[0]}({', '.join(parts)})")
        else:
            raise SyntaxError(f"unsupported statement: {' '.join(stmt)}")
        stmt.clear()

    i = 0
    while i < len(tokens):
        t, u = tokens[i], tokens[i].upper()
        if u in ("IF", "ELSIF"):
            flush()
            j = next(k for k in range(i, len(tokens)) if tokens[k].upper() == "THEN")
            cond = _expr(tokens[i + 1:j], fb_names)
            if u == "IF":
                lines.append("    " * indent + f"if {cond}:")
            else:
                indent -= 1
                lines.append("    " * indent + f"elif {cond}:")
            indent += 1
            lines.append("    " * indent + "pass")
            i = j + 1
            continue
        if u == "ELSE":
            flush()
            indent -= 1
            lines.append("    " * indent + "else:")
            indent += 1
            lines.append("    " * indent + "pass")
        elif u == "END_IF":
            flush()
            indent -= 1
        elif t == ";":
            flush()
        else:
            stmt.append(t)
        i += 1
    flush()
    if indent != 0:
        raise SyntaxError("unbalanced IF / END_IF")
    return "\n".join(lines)


class Program:
    """Load one PROGRAM from a .st file and run it scan by scan."""

    def __init__(self, path):
        text = _strip_comments(Path(path).read_text(encoding="utf-8"))
        m = re.search(r"\bPROGRAM\s+(\w+)(.*)\bEND_PROGRAM\b", text, re.S)
        if not m:
            raise SyntaxError("no PROGRAM ... END_PROGRAM block")
        self.name = m.group(1)
        inner = m.group(2)
        last_end_var = [x.end() for x in re.finditer(r"\bEND_VAR\b", inner)][-1]
        self.vars = _parse_vars(inner[:last_end_var])
        fb_names = {n for n, (_, t, _) in self.vars.items() if t == "TON"}
        self.python_source = _translate_body(_tokenize(inner[last_end_var:]), fb_names)
        self._code = compile(self.python_source, f"<{self.name}>", "exec")
        self.clock = _Clock()
        self.time_ms = 0
        self.state = {}
        for n, (_, vtype, init) in self.vars.items():
            if vtype == "TON":
                t = TON()
                t._clock = self.clock
                self.state[n] = t
            elif vtype == "TIME":
                self.state[n] = _time_ms(init) if init else 0
            else:
                self.state[n] = (init or "FALSE").upper() == "TRUE"
        self.inputs = [n for n, v in self.vars.items() if v[0] == "VAR_INPUT"]
        self.outputs = [n for n, v in self.vars.items() if v[0] == "VAR_OUTPUT"]

    def scan(self, dt_ms=10, **inputs):
        """One PLC cycle: read inputs, run the program, return the outputs."""
        for k, v in inputs.items():
            if k not in self.inputs:
                raise KeyError(f"{k} is not a VAR_INPUT of {self.name}")
            self.state[k] = bool(v)
        self.clock.dt_ms = dt_ms
        self.time_ms += dt_ms
        exec(self._code, {"__builtins__": {}}, self.state)
        return {k: self.state[k] for k in self.outputs}

    def __getitem__(self, name):
        return self.state[name]

    def active_steps(self):
        return [n for n, v in self.state.items() if re.fullmatch(r"X\d+", n) and v is True]

"""Run one scenario per program, save the traces and draw timing diagrams.

    python scripts/run_scenarios.py

Writes results/hoist_trace.csv, results/starter_trace.csv and
docs/images/hoist_timing.png, docs/images/starter_timing.png.
"""
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from plcsim.plants import HoistCabin  # noqa: E402
from plcsim.st import Program  # noqa: E402

RESULTS = ROOT / "results"
IMAGES = ROOT / "docs" / "images"
SCAN_MS = 10
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

# (start s, end s, button) presses for each scenario
HOIST_PRESSES = [(0.5, 0.7, "ae2"), (6.0, 6.2, "ae1"), (9.0, 9.2, "ae1"), (11.0, 11.2, "ae0")]
HOIST_END = 16.0
STARTER_PRESSES = [(0.5, 0.7, "S1"), (2.0, 2.2, "S2"), (3.0, 3.2, "S0"), (4.0, 4.2, "S2"),
                   (8.5, 8.7, "S2"), (10.5, 10.7, "S0")]
STARTER_END = 12.0


def pressed(t, presses, name):
    return any(a <= t < b and n == name for a, b, n in presses)


def run_hoist():
    plc = Program(ROOT / "plc" / "hoist.st")
    cab = HoistCabin(position=0.0)
    rows = []
    for k in range(int(HOIST_END * 1000 / SCAN_MS)):
        t = k * SCAN_MS / 1000
        buttons = {b: pressed(t, HOIST_PRESSES, b) for b in ("ae0", "ae1", "ae2")}
        sensors = cab.sensors()
        out = plc.scan(SCAN_MS, **sensors, **buttons)
        cab.step(out["CM"], out["CD"], SCAN_MS / 1000)
        rows.append({"t_s": round(t, 3), **{k2: int(v) for k2, v in {**sensors, **buttons}.items()},
                     "CM": int(out["CM"]), "CD": int(out["CD"]),
                     "step": plc.active_steps()[0], "position_floors": round(cab.position, 4)})
    return rows


def run_starter():
    plc = Program(ROOT / "plc" / "motor_starter_timed.st")
    rows = []
    for k in range(int(STARTER_END * 1000 / SCAN_MS)):
        t = k * SCAN_MS / 1000
        buttons = {b: pressed(t, STARTER_PRESSES, b) for b in ("S0", "S1", "S2")}
        out = plc.scan(SCAN_MS, **buttons)
        rows.append({"t_s": round(t, 3), **{b: int(v) for b, v in buttons.items()},
                     **{o: int(v) for o, v in out.items()}, "step": plc.active_steps()[0],
                     "timer_ms": plc["StopDelay"].ET})
    return rows


def save(rows, path):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelcolor=TEXT, labelsize=9)
    ax.grid(True, axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def digital_rows(ax, t, signals):
    """Draw several 0/1 signals as stacked step lines, one row each."""
    for i, (label, values, color) in enumerate(signals):
        base = (len(signals) - 1 - i) * 1.5
        ax.fill_between(t, base, [base + 0.9 * v for v in values], step="post", color=color, alpha=0.25, lw=0)
        ax.step(t, [base + 0.9 * v for v in values], where="post", color=color, lw=1.6)
    ax.set_yticks([(len(signals) - 1 - i) * 1.5 + 0.45 for i in range(len(signals))])
    ax.set_yticklabels([s[0] for s in signals])
    ax.set_ylim(-0.3, len(signals) * 1.5)


def plot_hoist(rows):
    t = [r["t_s"] for r in rows]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 5.2), dpi=150, sharex=True,
                                 gridspec_kw={"height_ratios": [1.1, 1.4]})
    style(a1)
    style(a2)
    a1.plot(t, [r["position_floors"] for r in rows], color=BLUE, lw=2)
    a1.set_yticks([0, 1, 2])
    a1.set_yticklabels(["floor 0", "floor 1", "floor 2"])
    a1.grid(True, axis="y", color=GRID, linewidth=0.8)
    a1.set_title("hoist.st: cabin position and PLC signals", color=TEXT, fontsize=11, loc="left")
    for a, b, n in HOIST_PRESSES:
        a1.annotate(f"call {n[-1]}", (a, 2.35), color=TEXT, fontsize=8, ha="left")
        a1.axvline(a, color=MUTED, lw=0.8, ls=":")
    a1.set_ylim(-0.2, 2.6)
    digital_rows(a2, t, [
        ("ae0", [r["ae0"] for r in rows], MUTED), ("ae1", [r["ae1"] for r in rows], MUTED),
        ("ae2", [r["ae2"] for r in rows], MUTED),
        ("CM (up)", [r["CM"] for r in rows], BLUE), ("CD (down)", [r["CD"] for r in rows], ORANGE),
    ])
    a2.set_xlabel("Time [s]", color=TEXT)
    fig.tight_layout()
    fig.savefig(IMAGES / "hoist_timing.png")
    plt.close(fig)


def plot_starter(rows):
    t = [r["t_s"] for r in rows]
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=150)
    style(ax)
    digital_rows(ax, t, [
        ("S1 start 1", [r["S1"] for r in rows], MUTED), ("S2 start 2", [r["S2"] for r in rows], MUTED),
        ("S0 stop", [r["S0"] for r in rows], MUTED),
        ("KM1", [r["KM1"] for r in rows], BLUE), ("KM2", [r["KM2"] for r in rows], ORANGE),
        ("X3 stop delay", [int(r["step"] == "X3") for r in rows], AQUA),
    ])
    ax.set_xlabel("Time [s]", color=TEXT)
    ax.set_title("motor_starter_timed.st: S2 is ignored while running and during the 5 s delay",
                 color=TEXT, fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(IMAGES / "starter_timing.png")
    plt.close(fig)


def main():
    IMAGES.mkdir(parents=True, exist_ok=True)
    hoist = run_hoist()
    starter = run_starter()
    save(hoist, RESULTS / "hoist_trace.csv")
    save(starter, RESULTS / "starter_trace.csv")
    plot_hoist(hoist)
    plot_starter(starter)

    def edges(rows, key):
        return [r["t_s"] for prev, r in zip(rows, rows[1:]) if r[key] and not prev[key]]
    print("hoist: CM on at", edges(hoist, "CM"), "| CD on at", edges(hoist, "CD"))
    print("hoist: final floor", round(hoist[-1]["position_floors"]))
    print("starter: KM1 on at", edges(starter, "KM1"), "| KM2 on at", edges(starter, "KM2"))
    print("saved results/hoist_trace.csv, results/starter_trace.csv and 2 figures in docs/images/")


if __name__ == "__main__":
    main()

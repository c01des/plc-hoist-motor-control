# PLC Hoist and Motor Starter (Grafcet to Structured Text)

> Two Siemens S7-1200 automation labs, a 3-floor hoist and a reversing motor starter, rewritten from Grafcet and ladder into IEC 61131-3 Structured Text and tested in closed loop on a PC.

![PLC](https://img.shields.io/badge/PLC-Siemens%20S7--1200-009999)
![Language](https://img.shields.io/badge/IEC%2061131--3-Structured%20Text-blue)
![Tests](https://img.shields.io/badge/tests-32%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-academic%20labs%202024%2F2025-lightgrey)

**Project status.** Two automation lab assignments (TP) at ENSAM Rabat, 2024/2025, in the Electrical Energy and Digital Industries engineering program, done as a team of two (Raja Elhassan and Safae El Barge). In the lab, the Grafcets were written in ladder in Siemens TIA Portal, tested in PLCSIM and on the real benches. The TIA Portal project files were not kept, so this repository **rebuilds the logic** from the reports: the Grafcets, the transition tables and photos of the ladder networks. The Structured Text programs, the PC runner, the tests and the figures were written for this repository. The lab photos are from the original reports.

---

## 2. Overview

### Short Explanation

A PLC reads buttons and sensors, runs a program in a loop every few milliseconds, and switches outputs such as motor contactors. Grafcet is a graphical way to describe that program as steps and transitions. In these labs, a Grafcet was drawn for each machine and translated into ladder logic. Here the same Grafcets are written in Structured Text, the text language of IEC 61131-3, and checked against simple machine models.

![Lab bench: hoist model and S7-1200 PLC](docs/images/lab_hoist_bench.jpg)

| | |
|---|---|
| **Problem** | Control a 3-floor hoist from call buttons, and start a 3-phase motor in two directions without ever closing both contactors. |
| **Solution** | Grafcet for each machine, translated into ladder (in the lab) and into Structured Text (here). A second version of the motor starter adds a 5 s wait after a stop before the direction can change. |
| **Validation** | In the lab: PLCSIM and the real benches (from the reports). Here: 32 automated tests that run the `.st` files scan by scan against a cabin model and a contactor model. |

### Key results

| Result | Value | Source |
|---|---|---|
| Programs | 3 Structured Text programs: `hoist.st`, `motor_starter.st`, `motor_starter_timed.st` | `plc/` |
| Automated tests | 32 tests, all pass, including a randomised run of 3000 scans for each starter | [test output](results/test_output.txt) |
| Hoist | Goes to each called floor from each other floor (6 cases) and back to the waiting step | `tests/test_hoist.py` |
| Motor starter | KM1 and KM2 never TRUE in the same scan, stop has priority, direct reversal blocked | `tests/test_motor_starter.py` |
| Stop delay | After a stop, a new start is refused until the 5 s timer (T#5S) has elapsed | [starter trace](results/starter_trace.csv) |
| Differences found | 2 typos in the report transition tables, checked against the ladder screenshots | [REVIEW.md](REVIEW.md) |

---

## 3. Table of contents

1. [PLC Hoist and Motor Starter](#plc-hoist-and-motor-starter-grafcet-to-structured-text)
2. [Overview](#2-overview)
3. [Table of contents](#3-table-of-contents)
4. [Key concepts](#4-key-concepts)
5. [Architecture](#5-architecture)
6. [How it works](#6-how-it-works)
7. [Project structure](#7-project-structure)
8. [How to run](#8-how-to-run)
9. [Results](#9-results)
10. [Configuration reference](#10-configuration-reference)
11. [Design decisions and limitations](#11-design-decisions-and-limitations)
12. [Possible extensions and FAQ](#12-possible-extensions-and-faq)
13. [Author and license](#13-author-and-license)

---

## 4. Key concepts

### Short Explanation

A Grafcet is a list of steps. One step is active at a time in these programs. A transition fires when its step is active and its condition (receptivity) is TRUE. Each step switches some outputs on.

| Concept | Meaning in this project |
|---|---|
| Scan cycle | The PLC reads all inputs, runs the program once, writes all outputs, and repeats. The tests use a 10 ms scan. |
| Step `Xn` | A BOOL that is TRUE while the step is active. `X1` (hoist) and `X0` (starter) are the initial steps. |
| Transition `Tn` | A BOOL condition: active step AND receptivity. |
| Set / reset | When `Tn` is TRUE, the next step is set and the current step is reset. This is how the ladder in the lab was written. |
| Interlock | `T1` needs `NOT S2` and `T2` needs `NOT S1`, and both need step `X0`, so one direction must stop before the other can start. |
| TON | IEC on-delay timer. Its output `Q` goes TRUE after its input has been TRUE for the preset time `PT`. |
| Structured Text | The text language of IEC 61131-3. Siemens calls its version SCL. |

---

## 5. Architecture

### Short Explanation

Each `.st` file is one PLC program. A small Python runner loads the file, translates it once, and runs it once per scan. Plant models close the loop: the hoist cabin moves when `CM` or `CD` is TRUE and switches its floor sensors.

### Visual Diagram: test bench

```mermaid
flowchart LR
    subgraph PLC["PLC program (plc/*.st)"]
        IN["inputs<br/>e0..e2, ae0..ae2<br/>or S0, S1, S2"] --> LOGIC["transitions<br/>set / reset of steps<br/>actions"]
        LOGIC --> OUT["outputs<br/>CM, CD<br/>or KM1, KM2, VS1, VS2"]
    end
    RUN["src/plcsim/st.py<br/>scan every 10 ms"] --> PLC
    OUT --> PLANT["src/plcsim/plants.py<br/>cabin model / contactor model"]
    PLANT -->|"floor sensors"| IN
    TEST["tests/ and scripts/<br/>button presses"] -->|"buttons"| IN
```

### Visual Diagram: hoist Grafcet (TP1)

```mermaid
flowchart TB
    X1(["X1 initial"]) -->|"T1: e0 or e1 or e2"| X2["X2 wait for a call"]
    X2 -->|"T21: ae0, not e0, no other call"| X3["X3 CD down"]
    X2 -->|"T22: ae1, at e0, no other call"| X4["X4 CM up"]
    X2 -->|"T23: ae1, at e2, no other call"| X5["X5 CD down"]
    X2 -->|"T24: ae2, not e2, no other call"| X6["X6 CM up"]
    X3 -->|"T31: e0"| X7["X7 arrived"]
    X4 -->|"T32: e1"| X7
    X5 -->|"T33: e1"| X7
    X6 -->|"T34: e2"| X7
    X7 -->|"T4: always"| X1
```

| Part | Role |
|---|---|
| `plc/*.st` | The three PLC programs |
| `src/plcsim/st.py` | Structured Text runner for the subset used (BOOL, TON, IF, AND, OR, NOT) |
| `src/plcsim/plants.py` | Cabin model and contactor model |
| `scripts/run_scenarios.py` | One scenario per machine, CSV traces and timing diagrams |

---

## 6. How it works

### Short Explanation

Each program has the same three parts, in the same order as the ladder networks in the lab: compute all transitions, then set and reset the steps, then write the outputs. Computing every transition first means a step lasts at least one scan.

### Hoist (TP1)

1. At start-up `X1` is active. As soon as the cabin is on a floor sensor, `T1` moves to `X2`.
2. In `X2` the program waits for exactly one call button. A call to the floor where the cabin already is does nothing.
3. Depending on the call and the current floor, one of `X3` to `X6` becomes active and drives `CM` (up) or `CD` (down).
4. When the target floor sensor turns on, the step passes to `X7`, then back to `X1` and `X2`.

| Input / output | Address in the lab | Meaning |
|---|---|---|
| `e0`, `e1`, `e2` | `%I0.0` to `%I0.2` | Cabin at floor 0, 1, 2 |
| `ae0`, `ae1`, `ae2` | `%I0.3` to `%I0.5` | Call button at floor 0, 1, 2 |
| `CM` | `%Q0.0` | Motor up |
| `CD` | `%Q0.1` | Motor down |

### Reversing motor starter (TP2)

```mermaid
flowchart TB
    X0(["X0 stopped"]) -->|"T1: S1, not S0, not S2"| X1["X1 KM1, VS1<br/>direction 1"]
    X0 -->|"T2: S2, not S0, not S1"| X2["X2 KM2, VS2<br/>direction 2"]
    X1 -->|"T4: S0"| X3["X3 stop delay<br/>TON 5 s<br/>(operation 2 only)"]
    X2 -->|"T3: S0"| X3
    X3 -->|"T5: timer done"| X0
```

In operation 1 (`motor_starter.st`) there is no `X3`: `T3` and `T4` go straight back to `X0`. In operation 2 (`motor_starter_timed.st`) the stop goes through `X3`, which waits 5 s so the motor can stop before it is started in the other direction.

| Input / output | Address in the lab | Meaning |
|---|---|---|
| `S1`, `S2` | `%I0.0`, `%I0.1` | Start in direction 1, direction 2 |
| `S0` | `%I0.2` | Stop |
| `KM1`, `KM2` | `%Q0.0`, `%Q0.1` | Contactors for direction 1, direction 2 |
| `VS1`, `VS2` | `%Q0.2`, `%Q0.3` | Lamps for direction 1, direction 2 |

![Original ladder of the stop delay in TIA Portal (photo from the TP2 report)](docs/images/ladder_timer_tia.jpg)

---

## 7. Project structure

### Short Explanation

`plc/` holds the PLC code. Everything in `src/`, `tests/` and `scripts/` exists only to run and check that code on a PC.

```text
plc-hoist-motor-control/
├── plc/
│   ├── hoist.st                  TP1: 3-floor hoist
│   ├── motor_starter.st          TP2, operation 1: two directions
│   └── motor_starter_timed.st    TP2, operation 2: two directions + 5 s stop delay
├── src/plcsim/
│   ├── st.py                     Structured Text runner (subset)
│   └── plants.py                 cabin and contactor models
├── tests/                        32 pytest tests
├── scripts/run_scenarios.py      scenarios, CSV traces, timing diagrams
├── results/                      traces and test output
├── docs/images/                  lab photos and figures
├── REVIEW.md                     sources, findings, assumptions
├── requirements.txt
└── LICENSE
```

---

## 8. How to run

### Short Explanation

You need Python 3.11 or newer. The runner and the tests use only the standard library and pytest; matplotlib is only needed for the figures.

### Install and test

```bash
git clone https://github.com/c01des/plc-hoist-motor-control.git
cd plc-hoist-motor-control
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

Expected output: `32 passed`.

### Run the scenarios and draw the timing diagrams

```bash
python scripts/run_scenarios.py
```

This writes `results/hoist_trace.csv`, `results/starter_trace.csv` and the two timing diagrams in `docs/images/`.

### Use the code on a real PLC

The `.st` files use plain IEC 61131-3 syntax. They can be pasted into a Structured Text POU in CODESYS or OpenPLC. For TIA Portal (SCL), declare the variables in the block interface or the tag table and keep the body. I/O addresses are in the comments. These ports were not tested on hardware for this repository.

---

## 9. Results

### Short Explanation

Both scenarios behave as the Grafcets describe. The tests also check rules that must hold at every scan: one active step, never both motor directions, never both contactors.

### Hoist scenario

![Hoist timing diagram: cabin position, call buttons, CM and CD](docs/images/hoist_timing.png)

Calls at 0.5 s (floor 2), 6 s (floor 1), 9 s (floor 1 again) and 11 s (floor 0). The cabin goes up, then down twice. The second call to floor 1 does nothing because the cabin is already there. Cabin speed in the model is 0.5 floor per second, a simulation choice.

### Motor starter scenario (operation 2)

![Motor starter timing diagram: buttons, KM1, KM2 and the stop delay step](docs/images/starter_timing.png)

S1 at 0.5 s starts direction 1. S2 at 2 s is ignored: the motor must stop first. S0 at 3 s stops the motor and starts the 5 s delay. S2 at 4 s is ignored because the delay is running. S2 at 8.5 s starts direction 2.

### Tests

| Group | Tests | What is checked |
|---|---|---|
| Hoist | 12 | Start-up, 6 floor-to-floor moves, call to current floor, two calls at once, call during travel, cabin between floors at start-up, 300 random button sequences |
| Motor starters | 14 | Start and hold, stop priority, both start buttons, blocked reversal, 5 s delay, 3000 random scans for each program |
| ST runner | 6 | Operators, IF / ELSIF / ELSE, initial values, TON timing, rejection of unsupported syntax |

### Lab tests (from the reports)

Both reports state that the programs were compiled, simulated in PLCSIM with a watch table, then wired and run on the real benches: an S7-1200 (CPU 1214C AC/DC/Rly) with the hoist model for TP1, and with contactors and a 3-phase motor for TP2. The reports show this with screenshots and photos, not with measured values.

| Hoist bench, PLC wiring | Motor bench |
|---|---|
| ![PLC wiring for the hoist lab](docs/images/lab_plc_wiring.jpg) | ![Motor starter bench with push buttons, contactors and motor](docs/images/lab_motor_bench.jpg) |

---

## 10. Configuration reference

### Short Explanation

The PLC programs have no settings apart from the timer preset. The other values belong to the PC test bench.

| Setting | Value | Where | Source |
|---|---|---|---|
| Stop delay preset | `T#5S` | `plc/motor_starter_timed.st` | TP2 ladder network 12 |
| Scan time | 10 ms | `tests/helpers.py`, `scripts/run_scenarios.py` | Choice for the PC bench |
| Cabin speed | 0.5 floor/s | `src/plcsim/plants.py` | Choice for the PC bench |
| Floor sensor width | plus or minus 0.02 floor | `src/plcsim/plants.py` | Choice for the PC bench |
| Random test seeds | 2025 (hoist), 7 (starters) | tests | Fixed, so runs repeat |

---

## 11. Design decisions and limitations

### Short Explanation

The goal was to keep the lab logic exactly as it was designed, and to make it testable without TIA Portal. Where the report table and the ladder screenshots differ, the ladder wins, because that is the code that ran on the PLC.

### Design decisions

- **Structured Text, not ladder.** Ladder needs a vendor editor. Structured Text is plain text, readable in a diff, and portable between IEC 61131-3 tools.
- **Same structure as the lab ladder.** Transitions first, then set / reset, then actions. This keeps the one-scan-per-step behaviour of the original.
- **Own runner instead of a full PLC runtime.** The runner supports only the subset used. Anything else raises an error, so the tests cannot pass on code the runner does not understand.
- **Initial step by initial value.** In the lab the initial step was set at start-up with a set coil. Here `X1 : BOOL := TRUE` (and `X0` for the starter) does the same.

### Limitations

- **Rebuilt, not original code.** The TIA Portal projects were not kept. Some ladder networks are not readable on the photos; for those the transition table of the report was used (see [REVIEW.md](REVIEW.md)).
- **No safety inputs.** The hoist trainer has an emergency stop, overtravel limit switches and an overload input, and the motor circuit has a thermal relay. None of them is in the lab Grafcets, so none is in this code.
- **Calls during travel are lost.** The hoist only reads calls in step `X2`. A button pressed and released while the cabin moves is not stored.
- **No homing.** If the cabin is between floors at start-up, the hoist waits in `X1` until a floor sensor turns on.
- **No HMI.** The TP2 HMI screen was not done in the lab, as the report says.
- **Simple plant models.** The cabin and contactor models check the logic, not the machine dynamics.

---

## 12. Possible extensions and FAQ

### Short Explanation

Natural next steps are the safety functions the lab left out and a run on a real PLC runtime.

```mermaid
flowchart LR
    A["Emergency stop and<br/>overtravel limits"] --> B["Store calls<br/>during travel"]
    B --> C["Run in OpenPLC<br/>or CODESYS"]
    C --> D["HMI screen<br/>for the starter"]
```

- Add the emergency stop and overtravel inputs as top-priority conditions.
- Store calls in memory bits so the hoist serves them in order.
- Load the `.st` files into OpenPLC or CODESYS and repeat the scenarios.

### FAQ

**Is this the code that ran in the lab?** No. The lab code was ladder in TIA Portal and was not kept. This is the same logic, rebuilt from the reports and the ladder photos.

**Why does a call to the current floor do nothing?** Each move transition needs the cabin to be away from the target floor (`NOT e0`, `NOT e1`, `NOT e2`).

**What happens if two call buttons are pressed together?** Nothing. Every move transition requires the other two buttons to be released.

**Why 5 s and not 3 s?** The TP2 text mentions both. The ladder network uses `T#5S`, so 5 s is used here.

---

## 13. Author and license

**Raja Elhassan** ([c01des](https://github.com/c01des))

Original lab work: Raja Elhassan and Safae El Barge. The Structured Text rebuild, runner, tests and documentation in this repository: Raja Elhassan.

Released under the [MIT License](LICENSE).

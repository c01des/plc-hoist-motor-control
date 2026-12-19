# Review notes

This file lists where each part of the repository comes from, what was rebuilt, what was found, and what is still open.

## 1. Sources

| Source | Location in your folders | Used for |
|---|---|---|
| TP1 report "Grafcet à l'aide de TIA Portal" (hoist, PDF 10 pages, also .docx) | `Projects/TP/RAYAM/TP1_Monte-charge _EL BARGE_RAJA.pdf` | Grafcet (figure 1), transition table, tag table with addresses, photos of ladder networks 1 to 12, bench photos |
| TP2 report "Démarrage direct 2 sens de marche et supervision par TIA Portal" (PDF 14 pages) | `Projects/TP/RAYAM/TP2_demarrage moteur  _EL BARGE_RAJA_2025.pdf` | Operation 1 and 2 descriptions, Grafcets, transition table, I/O table, ladder photos (networks 1 to 12, TON), bench photos, note that the HMI was not done |

Both reports name Raja Elhassan and Safae El Barge as authors. No TIA Portal project file (`.ap*`) for these labs was found in your folders, so no original code could be copied.

## 2. What is original and what is rebuilt

| Item | Status |
|---|---|
| Grafcet structure, transition conditions, actions, I/O names and addresses | From the reports (original work) |
| `plc/*.st` | Rebuilt for this repository from the items above |
| `src/plcsim/`, `tests/`, `scripts/`, `results/`, timing diagrams | Added for this repository |
| `docs/images/lab_*.jpg`, `docs/images/ladder_*_tia.jpg` | Your photos from the reports, re-encoded (metadata removed, max 1000 px) |

### Not included

| File | Reason |
|---|---|
| Both reports | Contain supervisor name and school logos; the facts used are cited in the README |
| Product photos of the S7-1200 and the hoist trainer, and the vendor feature list | Vendor material |
| Power and control wiring diagrams (TP2 figures 2 and 3) | Standard course diagrams, not your work |
| Photos of the TIA watch tables | Low value once the tests exist |

## 3. How each transition was rebuilt

Ladder photos were readable for networks 1, 2, 5, 6, 7, 8 (hoist) and 1, 2, 12 (starter). For the other networks the report table was used.

| Transition | Report table | Ladder photo | Used in `.st` |
|---|---|---|---|
| Hoist T1 | `(e0+e1+e2).X1` | Same (network 1) | Same |
| Hoist T21 | `(ae0↑ . /e1 . /ae1 . /ae2 . e0).X2` | `ae0 . /e0 . /ae1 . /ae2 . X2` (network 2) | Ladder |
| Hoist T22 | `(ae1↑ . /e1 . e0 . /ae0 . /ae2).X2` | Contacts visible, contact types not readable (network 3) | Table, without the edge |
| Hoist T23 | `(ae1↑ . /e1 . e2 . /ae0 . /ae2).X2` | Not visible | Table, without the edge |
| Hoist T24 | `(ae2↑ . /e2 . /ae0 . /ae1).X2` | `ae2 . /e2 . /ae0 . /ae1 . X2` (network 5) | Ladder |
| Hoist T31 to T34 | `e0.X3`, `e1.X4`, `e1.X5`, `e2.X6` | Same (networks 7, 8) | Same |
| Hoist T4 | `1.X7` | `/true . X7`, where `true` is a memory bit never set (network 6) | `X7` |
| Hoist CM, CD | `X6+X4`, `X5+X3` | Network 12 partly visible | Table |
| Starter T1 | `(/S0 . /S2 . S1).X1` | `S1 . /S0 . /S2 . X0` (network 1) | Ladder |
| Starter T2 | `(S2 . /S1 . /S0).X2` | `S2 . /S0 . /S1 . X0` (network 2) | Ladder |
| Starter T3, T4 | `S0.X2`, `S0.X1` | Network 3 partly visible | Table |
| Starter T5 (operation 2) | Not in a table | TON on `X3`, `PT = T#5S` (network 12) | Ladder |

## 4. Findings

| # | Finding | Effect in this repository |
|---|---|---|
| F1 | Hoist T21 in the report table says `e0` (cabin at floor 0) where the ladder says `NOT e0`. With `e0` the "go down to floor 0" branch could only start when the cabin is already at floor 0. The table also has `/e1`, which the ladder does not have. | Ladder version used; tests check every move |
| F2 | Hoist table T21 to T24 use rising edges (↑) of the call buttons; the ladder photos use plain contacts. | Plain contacts used. Effect: a call button still held when the cabin arrives is served at once, where an edge would need a new press |
| F3 | Starter table T1 and T2 use `X1` and `X2`; the Grafcet and the ladder use `X0`. | `X0` used |
| F4 | TP2 operation 2 text says 5 s in one sentence and 3 s in the next; the ladder preset is `T#5S`. | 5 s used |
| F5 | The TP1 report shows the step initialisation network under the title "OB100", but the screenshot is in Main [OB1] and uses a memory bit `Tag_1`. | Initial value `X1 := TRUE` used instead |
| F6 | Neither program uses the emergency stop, overtravel, overload or thermal relay inputs. | Listed under Limitations |
| F7 | The TP2 HMI part was not done in the lab (stated in the report). | No HMI claimed |

## 5. Assumptions

| # | Assumption | Why |
|---|---|---|
| A1 | One scan runs transitions, then set / reset, then actions, all in order | Order of the ladder networks in the photos |
| A2 | Cabin speed 0.5 floor/s, sensor width plus or minus 0.02 floor, scan 10 ms | Simulation choices only; they do not change the logic tested |
| A3 | These labs are described as lab work, not as the CV entries on SCADA or line automation | Your answer to Q1 ("not sure") |

## 6. Tests

| Check | Result |
|---|---|
| `python -m pytest` (Python 3.14, Windows 10) | 32 passed ([output](results/test_output.txt)) |
| Same in a fresh clone and fresh virtual environment | 32 passed; `run_scenarios.py` output identical to the committed files |
| Mermaid diagrams | 4 diagrams render with mermaid-cli 11 |

Not tested: the `.st` files in CODESYS, OpenPLC or TIA Portal, and on hardware. Linux and macOS. The clone URL works only after the repository is published.

## 7. Open questions

None.

(* Hoist (monte-charge) with 3 floors: Grafcet of TP1, written in IEC 61131-3 Structured Text.
   Source: TP1 report (Grafcet figure 1, transition table, ladder networks in TIA Portal).
   Variable names and the I/O addresses in the comments are the ones of the original TIA project.
   T21 follows ladder network 2 (call to floor 0 when the cabin is NOT at floor 0);
   the report table writes e0 instead of NOT e0, see REVIEW.md. *)
PROGRAM Hoist
VAR_INPUT
    e0 : BOOL;   (* %I0.0 cabin at floor 0 *)
    e1 : BOOL;   (* %I0.1 cabin at floor 1 *)
    e2 : BOOL;   (* %I0.2 cabin at floor 2 *)
    ae0 : BOOL;  (* %I0.3 call button floor 0 *)
    ae1 : BOOL;  (* %I0.4 call button floor 1 *)
    ae2 : BOOL;  (* %I0.5 call button floor 2 *)
END_VAR
VAR_OUTPUT
    CM : BOOL;   (* %Q0.0 motor up *)
    CD : BOOL;   (* %Q0.1 motor down *)
END_VAR
VAR
    X1 : BOOL := TRUE;  (* initial step, set at start-up *)
    X2, X3, X4, X5, X6, X7 : BOOL;
    T1, T21, T22, T23, T24, T31, T32, T33, T34, T4 : BOOL;
END_VAR

(* Receptivities (networks 1 to 10) *)
T1  := (e0 OR e1 OR e2) AND X1;
T21 := ae0 AND NOT e0 AND NOT ae1 AND NOT ae2 AND X2;  (* go down to floor 0 *)
T22 := ae1 AND NOT e1 AND e0 AND NOT ae0 AND NOT ae2 AND X2;  (* go up to floor 1 *)
T23 := ae1 AND NOT e1 AND e2 AND NOT ae0 AND NOT ae2 AND X2;  (* go down to floor 1 *)
T24 := ae2 AND NOT e2 AND NOT ae0 AND NOT ae1 AND X2;  (* go up to floor 2 *)
T31 := e0 AND X3;
T32 := e1 AND X4;
T33 := e1 AND X5;
T34 := e2 AND X6;
T4  := X7;

(* Step evolution with set / reset (networks 11 and after) *)
IF T1 THEN X2 := TRUE; X1 := FALSE; END_IF;
IF T21 THEN X3 := TRUE; X2 := FALSE; END_IF;
IF T22 THEN X4 := TRUE; X2 := FALSE; END_IF;
IF T23 THEN X5 := TRUE; X2 := FALSE; END_IF;
IF T24 THEN X6 := TRUE; X2 := FALSE; END_IF;
IF T31 THEN X7 := TRUE; X3 := FALSE; END_IF;
IF T32 THEN X7 := TRUE; X4 := FALSE; END_IF;
IF T33 THEN X7 := TRUE; X5 := FALSE; END_IF;
IF T34 THEN X7 := TRUE; X6 := FALSE; END_IF;
IF T4 THEN X1 := TRUE; X7 := FALSE; END_IF;

(* Actions *)
CM := X4 OR X6;
CD := X3 OR X5;
END_PROGRAM

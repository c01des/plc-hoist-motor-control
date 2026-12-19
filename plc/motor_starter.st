(* Direct start of a 3-phase motor in two directions: Grafcet of TP2, operation 1.
   Source: TP2 report (Grafcet, transition table, ladder networks 1 to 10 in TIA Portal).
   T1 follows ladder network 1 (step X0); the report table writes X1, see REVIEW.md. *)
PROGRAM MotorStarter
VAR_INPUT
    S1 : BOOL;   (* %I0.0 start direction 1 *)
    S2 : BOOL;   (* %I0.1 start direction 2 *)
    S0 : BOOL;   (* %I0.2 stop *)
END_VAR
VAR_OUTPUT
    KM1 : BOOL;  (* %Q0.0 contactor direction 1 *)
    KM2 : BOOL;  (* %Q0.1 contactor direction 2 *)
    VS1 : BOOL;  (* %Q0.2 lamp direction 1 *)
    VS2 : BOOL;  (* %Q0.3 lamp direction 2 *)
END_VAR
VAR
    X0 : BOOL := TRUE;  (* initial step: motor stopped *)
    X1, X2 : BOOL;
    T1, T2, T3, T4 : BOOL;
END_VAR

(* Receptivities *)
T1 := S1 AND NOT S0 AND NOT S2 AND X0;
T2 := S2 AND NOT S0 AND NOT S1 AND X0;
T3 := S0 AND X2;
T4 := S0 AND X1;

(* Step evolution *)
IF T1 THEN X1 := TRUE; X0 := FALSE; END_IF;
IF T2 THEN X2 := TRUE; X0 := FALSE; END_IF;
IF T3 THEN X0 := TRUE; X2 := FALSE; END_IF;
IF T4 THEN X0 := TRUE; X1 := FALSE; END_IF;

(* Actions *)
KM1 := X1;
VS1 := X1;
KM2 := X2;
VS2 := X2;
END_PROGRAM

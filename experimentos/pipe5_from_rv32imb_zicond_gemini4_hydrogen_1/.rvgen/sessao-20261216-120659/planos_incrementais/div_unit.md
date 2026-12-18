## Publica — incremento 1

Behavior: From idle, accepting a start assertion keeps busy asserted and done deasserted for exactly 32 execution cycles, transitions to a 1-cycle done pulse with busy deasserted and the valid quotient on result, and then returns to idle with result retained.
Coverage gap: Cycle-accurate busy/done handshake timing from idle launch
Prerequisites: Asynchronous reset initialization and basic unsigned division result completion established by test_div_unit_smoke_divu.
New factor: Cycle-accurate busy/done handshake progression across the 32-cycle execution window
Stimulus: Initialize the divider to idle via reset, trigger an unsigned division on small positive operands with a brief start assertion, and observe the public status and output ports through execution, completion, and return to idle.
Support/witness path: Support sequence uses the reset-to-idle initialization and basic unsigned division launch already witnessed by the passing smoke test.
Public observations: Idle shows busy deasserted and done deasserted; the execution window maintains busy asserted and done deasserted for 32 cycles; completion deasserts busy and asserts done for a single cycle with the expected quotient on result; post-completion returns done to deasserted with busy deasserted and result retained.
Forbidden: Do not inspect internal counters or state signals; do not mutate operands during execution; do not hold start asserted across completion; do not mix reset-during-operation or other division modes into this test.

## Publica — incremento 2

Behavior: Selecting among the four div_op modes produces the corresponding signed quotient (DIV), unsigned quotient (DIVU), signed remainder (REM), or unsigned remainder (REMU) on result when each operation completes.
Coverage gap: Operation decoding via div_op for signed and unsigned quotient and remainder modes
Prerequisites: Idle state entry, start acceptance, 32-cycle execution window, and done completion output for DIVU (witnessed by test_div_unit_smoke_divu and test_div_unit_handshake_timing_divu)
New factor: Operation selection via div_op
Stimulus: Use a single fixed operand pair consisting of a small-magnitude negative signed dividend (whose two's-complement bit pattern has the most significant bit set) and a small positive divisor greater than one that does not divide it evenly, and run one operation from idle for each of the four div_op mode selections so all four modes yield mutually distinct outputs.
Support/witness path: Support sequence applies reset to establish idle, triggers each operation via start while keeping operands constant until completion, and reads result when done indicates completion on the public output ports.
Public observations: Under the signed quotient mode (DIV), result upon done reflects the negative quotient truncated toward zero.; Under the unsigned quotient mode (DIVU), result upon done reflects the unsigned quotient treating the dividend as a large positive value.; Under the signed remainder mode (REM), result upon done reflects the negative remainder matching the sign of the dividend.; Under the unsigned remainder mode (REMU), result upon done reflects the unsigned remainder.
Forbidden: Do not inspect or assert internal unit state or hierarchical signals.; Do not combine mid-operation asynchronous reset, operand mutation during busy, division by zero, or signed overflow into this test case.; Do not enumerate multiple operand pairs or claim the support handshake sequence as newly covered behavior.

## Publica — incremento 3

Behavior: When divisor is zero, DIV and DIVU produce all-ones while REM and REMU produce the original latched dividend upon completion.
Coverage gap: Division by zero edge case (zero divisor across DIV, DIVU, REM, and REMU)
Prerequisites: Cycle-accurate idle-to-done handshake progression (lote-001-caso-01); Four-mode div_op operation decoding for DIV, DIVU, REM, and REMU (lote-002-caso-01)
New factor: Zero divisor handling
Stimulus: From the idle state, run each of the four division and remainder operations with a zero divisor and a representative non-zero dividend distinguishable from both zero and all-ones.
Support/witness path: Standard public start-to-done transaction driving div_op, dividend, divisor, and start while observing done and result.
Public observations: done asserts upon completion for each operation; result equals all-ones for DIV and DIVU; result equals the latched dividend for REM and REMU
Forbidden: Accessing internal hierarchy or non-port signals; Enumerating multiple homogeneous non-zero dividends; Combining asynchronous reset, input mutation, or signed overflow in this case

## Publica — incremento 4

Behavior: Verify that when the dividend is the minimum 32-bit signed integer and the divisor is minus one (all-ones), signed division saturates/wraps per RV32M to the minimum 32-bit signed integer, signed remainder produces zero, unsigned division produces zero, and unsigned remainder preserves the dividend.
Coverage gap: Signed overflow boundary (minimum 32-bit signed dividend with minus-one divisor) across DIV, DIVU, REM, and REMU
Prerequisites: Idle-to-busy-to-done 32-cycle handshake timing (lote-001-caso-01); Operation selector decoding across DIV, DIVU, REM, and REMU (lote-002-caso-01)
New factor: Signed overflow boundary handling for the minimum 32-bit signed dividend divided by minus one
Stimulus: A scenario class starting from idle after reset that launches one complete operation for each of the four division and remainder modes (DIV, DIVU, REM, and REMU) using the minimum 32-bit signed integer as the dividend and the all-ones minus-one pattern as the divisor, letting each transaction return to idle before starting the next.
Support/witness path: Standard reset-to-idle initialization and normal start-to-done handshake transactions observed exclusively through the public ports of div_unit.
Public observations: Upon completion of each operation when done is asserted and busy is deasserted, result matches the minimum 32-bit signed value for DIV, zero for REM, zero for DIVU, and the unsigned value with only the most significant bit set for REMU.
Forbidden: Do not repeat division-by-zero cases already covered in the suite; Do not combine multiple new semantic factors such as mid-operation reset or input mutation while busy; Do not include adjacent non-overflow operand pairs in this case; Do not inspect or assert internal signals outside the declared entity ports


## Publica — incremento 1

Behavior: Verbatim clocked load of next_pc into pc while rst is deasserted.
Coverage gap: Normal-operation clocked update has no public-port witness; the passing suite only witnesses the asynchronous reset override.
Prerequisites: The asynchronous reset override is already witnessed by the current passing test and is used only as support to establish the known all-zero pc and a deasserted rst; no untested load or hold behavior is required.
New factor: Clocked capture of next_pc into pc when rst is deasserted.
Stimulus: Normal-operation scenario class: rst is deasserted, the register is in the known reset state, and next_pc carries one distinguishable nonzero value with bit 0 set and the sign bit set while a clock update occurs.
Support/witness path: Support only: use the already-passing asynchronous reset to force pc to all-zero with a nonzero next_pc, then deassert rst away from the clock update; the public witness is the pc port after the clock update being bit-for-bit equal to the driven next_pc.
Public observations: pc is all-zero before the update as reset support; after the update pc equals the driven next_pc exactly, including bit 0 and the sign bit, which fails a constant-zero output, an incrementer, hold-previous, sign extension, truncation, or bit-0 masking.
Forbidden: Do not inspect internals; do not count the reset support as new coverage; do not change rst and next_pc at the same update; do not add cases that only vary next_pc literals; do not assert alignment, increment, masking, or sign extension.

## Publica — incremento 2

Behavior: edge-triggered hold during the stable high clock level: no 0-to-1 transition means pc does not follow next_pc while clk is high
Coverage gap: Timing class 2, high-phase half: with rst deasserted and clk stable at the high level, pc must hold its loaded value even when next_pc changes; only a 0-to-1 clock transition may update pc. The current suite witnesses the low-phase pre-edge hold and one verbatim load, but not the high-level no-edge hold.
Prerequisites: already witnessed by test_pc_reg_async_reset: asynchronous active-high reset forces pc to the all-zero value without a clock edge and ignores next_pc; already witnessed by lote-001-caso-01: with rst deasserted, one capturing edge copies a distinguishable nonzero next_pc verbatim into pc, and pc holds that value before the edge while clk is low
New factor: hold while clk is stable high with next_pc changed and no 0-to-1 transition
Stimulus: scenario class: after reset support and one already-witnessed capturing edge that loads a distinguishable nonzero next_pc, keep rst deasserted and keep clk at the high level; change next_pc once to a different value while no 0-to-1 transition occurs; observe pc during that high-level no-edge interval
Support/witness path: public ports only: assert rst asynchronously to force pc to all-zero, deassert rst away from a capturing edge, then let one capturing edge copy the nonzero next_pc into pc; these establish a known nonzero pc with rst deasserted and are support, not the new focal fact
Public observations: while clk is high and rst is deasserted, after next_pc is changed to a different value, pc still exactly equals the previously loaded 32-bit value; pc does not follow the new next_pc during the high-level no-edge interval; the focal witness is the unchanged pc, not the earlier reset or load
Forbidden: do not inspect internal signals, processes, or hierarchy; do not count the async reset or the first verbatim load as newly covered; do not combine this case with reset-priority-over-clock, loaded-zero, self-loop, or multi-value enumeration; do not change rst and next_pc at the same capturing edge; do not require instruction encodings or CPU-level behavior; pc_reg has no instruction port

## Publica — incremento 3

Behavior: While rst is active, a capturing clock edge does not load next_pc; reset dominates the clock and pc stays at the reset constant.
Coverage gap: Reset priority over capturing clock edges: clock edges that occur while rst is active-high must be ignored, so pc remains the all-zero reset constant even when next_pc is nonzero or changing.
Prerequisites: Asynchronous reset override with rst active and a nonzero next_pc already has a public-port witness forcing pc to the all-zero constant without a clock edge; deasserting rst alone does not load, and the first capturing edge after deassert loads next_pc verbatim, both already witnessed through public ports.
New factor: capturing clock edges are ignored while reset is active
Stimulus: Scenario class: hold reset active across complete clock periods while next_pc carries a distinguishable nonzero value; release reset away from a capture point only as support to confirm normal loading resumes afterward.
Support/witness path: Support only: use the already-passing asynchronous reset to establish the all-zero pc, keep rst active across full clock periods with next_pc driven nonzero, then deassert rst mid-low and use one later capture point to show the verbatim load path still works; do not count that support reset/load sequence as new coverage.
Public observations: After each capture point that occurs while rst is active, pc is exactly the 32-bit all-zero reset constant regardless of next_pc, and no intermediate next_pc value appears on pc; after rst is released away from a capture point, pc remains all-zero until the next capture point and then equals the driven next_pc bit-for-bit.
Forbidden: Do not inspect internal signals or registers; do not use reserved, illegal, unallocated, or malformed encodings; do not change rst and next_pc at the same capture point; do not count the support reset/load sequence as newly covered; do not enumerate all 32-bit values or add a second compound case.

## Publica — incremento 4

Behavior: At a capturing clock edge with reset deasserted, pc takes the full 32-bit next_pc value even when that value is the all-zero word; the resulting all-zero pc is a loaded value, not the asynchronous reset value.
Coverage gap: Reset-zero versus loaded-zero distinction: no public-port witness shows that the all-zero word can be captured by a normal clocked load while reset is deasserted after a nonzero pc.
Prerequisites: Already passing: asynchronous reset forces the all-zero pc; reset-dominant edges keep pc all-zero while reset is active; a verbatim nonzero clocked load is observable; pc holds when no capturing edge occurs.
New factor: clocked load of the all-zero word while reset is deasserted
Stimulus: Scenario class: with reset deasserted and a nonzero pc already established, present the all-zero word on next_pc for one capturing edge and observe pc immediately before and immediately after that edge.
Support/witness path: Support only: use the already-passing asynchronous reset to establish the all-zero pc, then one already-passing verbatim nonzero load to establish a nonzero pc. The focal witness is the next single capturing edge with next_pc driven to the all-zero word while rst remains deasserted.
Public observations: Immediately before the focal capture, pc equals the prior nonzero loaded word; immediately after the focal capture, pc equals the all-zero 32-bit word exactly, with no masking; rst is deasserted at the capture.
Forbidden: Do not count the reset or the prior nonzero load as newly covered; do not add another nonzero literal load, which would repeat the verbatim-load relation; do not change rst and next_pc at the same capture point; do not require internals, self-loop behavior, exhaustive values, or more than this one remaining case.


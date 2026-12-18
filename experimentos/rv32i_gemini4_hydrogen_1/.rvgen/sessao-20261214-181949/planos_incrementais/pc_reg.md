## Publica — incremento 1

Behavior: When rst is asserted high, pc asynchronously becomes all zeros regardless of previously captured state or a non-zero value on next_pc, without waiting for a clock transition.
Coverage gap: Asynchronous active-high reset clearing pc to zero without a clock transition
Prerequisites: Synchronous capture of a non-zero next_pc value with rst low (witnessed by test_pc_reg_capture)
New factor: Asynchronous reset assertion clearing captured pc to zero
Stimulus: Establish a non-zero captured pc value as support, then assert rst high while holding the clock steady and keeping next_pc non-zero.
Support/witness path: Use the already-witnessed synchronous capture with rst low as support to place a non-zero value on pc, then assert rst high and observe pc immediately drop to zero through the public pc port without any clock transition.
Public observations: pc immediately equals all zeros after rst is asserted high with clk steady and next_pc still non-zero
Forbidden: Do not inspect internal signals or hierarchy; Do not combine reset deassertion or clock-edge priority into this case; Do not enumerate multiple data values or test patterns

## Publica — incremento 2

Behavior: While reset is active high and next_pc holds a non-zero value, synchronous clock activity is overridden and pc remains zero.
Coverage gap: Reset priority over synchronous clock capture when reset is active and next_pc is non-zero
Prerequisites: Synchronous capture of a non-zero next_pc when reset is inactive (test_pc_reg_capture); Asynchronous reset clearing pc to zero when reset is active (test_pc_reg_async_reset)
New factor: Reset dominance over synchronous clock update
Stimulus: Scenario class in which reset is held active while a non-zero next program counter value is applied during synchronous clock operation.
Support/witness path: Directly observable through the public pc output port without needing a multi-instruction or internal witness path.
Public observations: Public output pc remains all zeros while rst is high and next_pc is non-zero across clock operation.
Forbidden: Accessing internal signals or hierarchy; Combining reset deassertion stability, bit-exact boundary pattern sweeps, or falling-edge hold checks into this case

## Publica — incremento 3

Behavior: Deasserting rst from active to inactive without a concurrent clock update keeps pc cleared at zero even when next_pc is non-zero, and pc only captures next_pc on the first subsequent synchronous update.
Coverage gap: Reset deassertion stability (strategy item 2): transitioning rst from active to inactive with non-zero next_pc while clk is steady must leave pc at zero until the next synchronous capture.
Prerequisites: test_pc_reg_capture (synchronous capture of next_pc when rst is inactive); test_pc_reg_reset_priority (active rst holds pc cleared despite non-zero next_pc)
New factor: Reset deassertion stability prior to synchronous capture
Stimulus: Start in the reset-active state with a non-zero next program counter input, release reset to inactive while the clock stays steady, and then perform one synchronous update cycle with that same non-zero input.
Support/witness path: Support drives active reset with a non-zero next_pc to establish the zeroed state, deasserts reset without triggering a synchronous update to observe pc remaining zero, and then performs a synchronous update to confirm pc captures next_pc.
Public observations: pc remains zero immediately after rst transitions from active to inactive while clk stays steady; pc equals the applied non-zero next_pc after the subsequent synchronous update
Forbidden: Inspecting internal hierarchy or internal state; Combining falling-edge immunity or multi-pattern 32-bit routing checks into this case; Varying next_pc between reset release and the synchronous capture

## Publica — incremento 4

Behavior: With reset inactive, pc retains its previously captured value when next_pc changes while clk is steady high, during a high-to-low clk transition, and while clk is steady low, updating only on the subsequent low-to-high clk transition.
Coverage gap: Clock-edge selectivity and hold behavior with reset inactive (Strategy 4: inter-edge next_pc changes and falling-edge immunity)
Prerequisites: Synchronous capture of next_pc with reset inactive (witnessed by test_pc_reg_capture)
New factor: Retention of captured pc value when next_pc changes outside rising clk transitions
Stimulus: Establish a known nonzero captured value with reset inactive, then vary the next program counter input between synchronous update events—while the clock remains steady and across its high-to-low transition—before allowing one subsequent update event.
Support/witness path: Support: perform an initial synchronous capture of a nonzero next_pc value with rst low; then observe the public pc port directly across inter-edge next_pc changes and a high-to-low clk transition, followed by a confirming synchronous capture.
Public observations: pc equals the initially captured nonzero value after the support capture; pc remains equal to the initially captured value after next_pc changes while clk stays high; pc remains equal to the initially captured value across the high-to-low transition of clk and after next_pc changes while clk stays low; pc updates to the newest next_pc value after the next low-to-high transition of clk
Forbidden: Do not assert rst during the hold and falling-edge immunity checks; Do not access internal signals or hierarchy; Do not combine unrelated reset or bit-pattern sweeps into this case


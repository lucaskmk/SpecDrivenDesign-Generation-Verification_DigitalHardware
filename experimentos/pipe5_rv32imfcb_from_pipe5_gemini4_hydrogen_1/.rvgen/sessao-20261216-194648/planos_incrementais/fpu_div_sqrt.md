## Publica — incremento 1

Behavior: Transitioning from idle upon a start request for a finite normal binary32 division asserts busy during multi-cycle computation, then lowers busy while asserting done for one cycle with the rounded quotient on result and zeroed exception flags on fflags.
Coverage gap: Normal start-to-done multi-cycle handshake execution for finite FDIV.S
Prerequisites: Asynchronous reset clears result to zero while idle
New factor: multi-cycle start-to-done handshake execution for finite normal division
Stimulus: Release asynchronous reset to idle, assert start with division selected and two positive normal finite operands whose exact quotient differs from the square root of the dividend, then deassert start once execution begins.
Support/witness path: Assert asynchronous reset initially as support to place the unit into a clean idle state before issuing the division request.
Public observations: busy transitions high while done remains low during active multi-cycle execution; done transitions high while busy returns low upon completion; result equals the exact IEEE-754 binary32 quotient at completion; fflags reports zero exceptions raised at completion
Forbidden: Do not inspect internal state machines, counters, or recurrence registers; Do not reassert start while busy is active or mutate operands mid-operation; Do not test square-root mode, subnormal operands, non-default rounding modes, or exception-flag boundaries in this case

## Publica — incremento 2

Behavior: Single-operand IEEE-754 binary32 square-root computation (FSQRT.S) on a finite positive normal operand under round-to-nearest-even, independent of operand b
Coverage gap: Operation decoding for square-root execution (FSQRT.S) with is_sqrt asserted
Prerequisites: Asynchronous reset clearing outputs and single-operation start-to-done multi-cycle handshake verified in the existing passing suite
New factor: Square-root operation selection via asserted is_sqrt
Stimulus: Scenario class with square-root mode selected, round-to-nearest-even rounding mode, a finite positive normal binary32 value with an exact representable square root on operand a, and a distinct finite positive normal value on operand b such that the quotient differs from the square root.
Support/witness path: Use the already-verified asynchronous reset sequence to reach idle, initiate a single operation via the public start port, and observe completion through the public done port.
Public observations: During active execution busy remains high and done remains low; upon completion done asserts while busy deasserts, result matches the exact binary32 square root of operand a rather than the quotient, and fflags indicates zero exceptions.
Forbidden: Do not vary rounding mode away from round-to-nearest-even, do not use subnormal, zero, negative, infinite, or NaN operands, do not test mid-operation reset, start-while-busy, input mutation, or back-to-back restart, and do not access internal DUT signals.

## Publica — incremento 3

Behavior: Executing FDIV.S with a finite non-zero normal dividend and a zero divisor completes the handshake with signed infinity matching the XOR of operand signs on result and asserts only the divide-by-zero (DZ) exception flag on fflags.
Coverage gap: Exception flags and IEEE-754 special values: FDIV.S division by zero (finite non-zero dividend divided by zero producing signed infinity and DZ flag in fflags)
Prerequisites: test_fpu_div_sqrt_reset_smoke (asynchronous reset clears result); test_fpu_div_sqrt_fdiv_normal_handshake (FDIV.S start-to-done multi-cycle handshake and idle state)
New factor: Division-by-zero detection in FDIV.S
Stimulus: Following asynchronous reset into idle, initiate a single FDIV.S operation using a finite positive normal dividend, a positive zero divisor, and round-to-nearest-ties-to-even mode, keeping inputs constant until completion.
Support/witness path: Use the already-witnessed asynchronous reset to idle sequence and single-operation start-to-done handshake via public ports, sampling result, fflags, busy, and done at completion.
Public observations: busy becomes asserted while executing and deasserts when done asserts; result equals positive infinity at completion; fflags reports only the divide-by-zero (DZ) flag asserted; done pulses for a single completion cycle while busy remains deasserted
Forbidden: Accessing internal DUT signals or hierarchy; Mixing other exception flags (NV, OF, UF, NX) or multiple rounding modes into the same case; Testing indeterminate zero-over-zero or infinity-over-infinity forms in this case; Adding unverified control edge behaviors such as mid-operation reset or back-to-back start

## Publica — incremento 4

Behavior: Executing FDIV.S with a negative finite normal dividend and a positive finite normal divisor whose quotient is exact produces the corresponding negative finite normal binary32 result with all exception flags clear.
Coverage gap: Sign extraction and sign-XOR propagation for negative finite operands in FDIV.S (all passing tests so far use non-negative operands only).
Prerequisites: Asynchronous reset clears result, fflags, busy, and done (verified in test_fpu_div_sqrt_reset_smoke and lote-001-caso-01).; Start-to-done multi-cycle handshake for positive finite normal FDIV.S under RNE (verified in lote-001-caso-01).
New factor: negative dividend sign propagation in FDIV.S
Stimulus: From a clean reset idle state, start a single FDIV.S operation in round-to-nearest-ties-to-even mode using a negative finite normal dividend and a positive finite normal divisor whose mathematical quotient is exact, holding inputs constant until completion.
Support/witness path: Support sequence: assert and release asynchronous reset to reach idle, assert start for FDIV.S with stable operands and rounding mode, and wait in the active busy window until completion.
Public observations: At completion, done is asserted and busy is deasserted.; result equals the negative finite normal binary32 quotient with sign bit set and exact magnitude.; fflags reports zero exceptions raised.
Forbidden: Do not change the rounding mode away from round-to-nearest-ties-to-even.; Do not use subnormal, zero, infinity, NaN, or inexact operands.; Do not combine multiple sign combinations or back-to-back operations in this test.; Do not assert reset mid-operation or mutate inputs while busy is high.; Do not reference or inspect internal DUT signals.


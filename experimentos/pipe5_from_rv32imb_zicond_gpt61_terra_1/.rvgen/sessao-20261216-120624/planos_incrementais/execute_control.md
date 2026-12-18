## Publica — incremento 1

Behavior: A valid LUI does not request a control-flow redirect.
Coverage gap: Non-redirecting behavior of a valid LUI
Prerequisites: The passing suite witnesses that a valid LUI routes the supplied immediate to result.; The passing suite does not observe redirect or redirect_target.
New factor: LUI does not redirect
Stimulus: A valid legal LUI with distinct, nonzero public data inputs.
Support/witness path: No support sequence is needed; the existing LUI result witness supplies the prerequisite.
Public observations: result equals the supplied immediate.; redirect is zero.; redirect_target is zero.
Forbidden: Do not use internal signals or hierarchy.; Do not use illegal or malformed instruction encodings.; Do not count the repeated LUI result check as new coverage.

## Publica — incremento 2

Behavior: An invalid LUI produces zero on all outputs.
Coverage gap: Suppression of a recognized operation's result when valid is low
Prerequisites: A valid LUI has a passing witness for its immediate result and absence of redirection.
New factor: Deasserted valid
Stimulus: A legal LUI with the same nonzero, distinct input values as the existing valid LUI witness, differing only in valid.
Support/witness path: The existing valid LUI case provides the comparison witness; no additional support sequence is needed.
Public observations: Result is zero.; Redirect is low.; Redirect target is zero.
Forbidden: Do not use internal signals or assume retained state.; Do not treat this case as evidence that valid suppresses a redirect that would otherwise occur.; Do not use illegal instruction encodings.

## Publica — incremento 3

Behavior: A valid ADD instruction produces zero on all three outputs because execute_control does not calculate ALU results.
Coverage gap: Default zero outputs for a valid legal ALU instruction.
Prerequisites: A valid LUI has a public witness for its result and absence of redirect.; An invalid LUI has a public witness for zero outputs.
New factor: Valid ALU opcode default behavior
Stimulus: A valid legal ADD instruction with distinct, nonzero PC, immediate, and operand inputs, using the same input values as the valid LUI witness.
Support/witness path: None; the behavior is directly observable at the public outputs.
Public observations: result is zero.; redirect is zero.; redirect_target is zero.
Forbidden: Do not use illegal or reserved instruction encodings.; Do not require internal signals.; Do not treat ALU computation as covered.

## Publica — incremento 4

Behavior: A valid AUIPC produces the supplied immediate added to the instruction PC, modulo 32 bits, without redirecting.
Coverage gap: AUIPC result routing
Prerequisites: The passing suite witnesses valid LUI immediate routing without redirect, invalid LUI suppression, and default zero outputs for a valid ADD. It does not yet witness AUIPC.
New factor: PC-relative AUIPC result calculation
Stimulus: Use a legal AUIPC instruction with distinct, nonzero inputs chosen to distinguish the expected sum from each input, without arithmetic wraparound.
Support/witness path: None; the result is directly observable through public ports.
Public observations: Compare result with the independently calculated 32-bit PC-plus-immediate sum; verify redirect and redirect_target are zero.
Forbidden: Do not use internal signals, malformed instructions, additional instruction classes, or arithmetic-boundary cases in this case.


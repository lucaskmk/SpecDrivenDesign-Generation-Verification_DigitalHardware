## Publica — incremento 1

Behavior: Deasserting valid suppresses the LUI outputs.
Coverage gap: Valid qualification of a nonzero LUI result
Prerequisites: The passing suite witnesses a valid LUI routing its supplied immediate to result.; The passing suite does not assert redirect or redirect_target.
New factor: Valid qualification
Stimulus: A legal LUI with a nonzero supplied immediate and valid deasserted.
Support/witness path: Use the same inputs with valid asserted as a support vector. Check the immediate result and inactive redirect outputs; do not count this support vector as new coverage.
Public observations: With valid deasserted, result is zero.; With valid deasserted, redirect is zero.; With valid deasserted, redirect_target is zero.
Forbidden: Accessing implementation internals; Using malformed or illegal instruction encodings; Claiming qualification coverage for other operation classes

## Publica — incremento 1

Behavior: An invalid instruction produces zero on all three outputs.
Coverage gap: Validity qualification of a LUI operation
Prerequisites: The passing suite witnesses the LUI immediate-to-result path with valid asserted. It does not check the redirect outputs.
New factor: Validity qualification
Stimulus: A legal LUI with a nonzero supplied immediate and otherwise identical binary inputs under asserted and deasserted valid.
Support/witness path: Use the asserted-valid LUI as the public baseline for the same inputs; this support is not a new coverage claim.
Public observations: For the baseline, result equals the supplied immediate and both redirect outputs are zero.; With valid deasserted, result, redirect, and redirect_target are zero.
Forbidden: Do not inspect implementation internals or assume retained state.; Do not use illegal or malformed instruction encodings.; Do not count the support baseline as a separate newly covered behavior.

## Publica — incremento 2

Behavior: A valid integer ADD instruction produces zero on all three outputs because ALU execution is outside this component’s responsibility.
Coverage gap: Default outputs for a valid, legally assembled instruction outside execute_control’s operation classes.
Prerequisites: The passing suite witnesses LUI immediate routing and valid qualification, including all three outputs for the qualified LUI vector.
New factor: Unsupported opcode defaulting
Stimulus: Use a legal integer ADD instruction with valid asserted and otherwise retain the inputs from the qualified LUI witness.
Support/witness path: None needed; the default outputs are directly observable.
Public observations: After combinational settling, result, redirect, and redirect_target are all zero.
Forbidden: Do not use illegal or reserved encodings, inspect internals, or require the ADD arithmetic result.

## Publica — incremento 3

Behavior: For a valid AUIPC, result is the current PC plus the supplied immediate.
Coverage gap: AUIPC result calculation has no public-port witness.
Prerequisites: The passing LUI tests witness routing of the supplied immediate.; The passing LUI qualification test checks all three outputs for a valid instruction.
New factor: Addition of the current PC to the supplied immediate.
Stimulus: A legal AUIPC instruction with valid asserted, a nonzero PC, and a positive supplied immediate whose sum is distinct from each input and does not wrap.
Support/witness path: None; the result is directly observable through public ports.
Public observations: Result equals the PC plus the supplied immediate.; Redirect and redirect_target are zero.
Forbidden: Do not inspect internal signals or require a clock.; Do not use an illegal or malformed instruction.; Do not add wraparound, negative-immediate, or unrelated decoding cases to this focal case.

## Publica — incremento 4

Behavior: A valid integer load produces the forwarded base plus the supplied immediate, modulo the word size, without redirecting.
Coverage gap: Integer load effective-address calculation from the forwarded base
Prerequisites: LUI result routing and valid qualification have public-port witnesses.; A legal unsupported ADD has a public-port witness for zero defaults.; AUIPC has a public-port witness for adding the supplied immediate to the PC.
New factor: Integer load effective-address calculation
Stimulus: A legal integer load with a positive supplied immediate and independently varied forwarded base; keep the other inputs fixed and distinguishable from the address result.
Support/witness path: None.
Public observations: For each base value, result equals the base plus the supplied immediate modulo the word size.; For each vector, redirect and redirect_target are zero.
Forbidden: Do not use internal signals or memory transactions.; Do not require alignment checking, load data, or trap behavior.; Do not use illegal or reserved instruction encodings.


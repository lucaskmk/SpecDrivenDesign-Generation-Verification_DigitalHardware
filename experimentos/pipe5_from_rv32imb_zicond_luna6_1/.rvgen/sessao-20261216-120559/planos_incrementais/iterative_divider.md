## Publica — incremento 1

Behavior: Interpret the dividend and divisor as unsigned when selecting quotient mode.
Coverage gap: Unsigned quotient (DIVU) result semantics are not witnessed.
Prerequisites: A passing public-port witness for accepting a request and observing its completion.; A passing signed-quotient request using a negative-bit-pattern dividend and a positive nonzero divisor.
New factor: Unsigned operand interpretation
Stimulus: Submit an unsigned-quotient request using the same negative-bit-pattern dividend and positive nonzero divisor as the existing signed-quotient case.
Support/witness path: None; the existing suite already witnesses request acceptance and completion timing.
Public observations: Observe the public result at completion and require it to equal the quotient under unsigned interpretation.
Forbidden: Do not inspect implementation internals.; Do not count the existing timing behavior as newly covered.

## Publica — incremento 2

Behavior: An unsigned remainder request returns the unsigned remainder of the dividend divided by the divisor.
Coverage gap: Unsigned remainder (REMU) selector and result transformation
Prerequisites: Unsigned quotient completion has a public-port witness.; The 32-period completion timing has a public-port witness.
New factor: remainder_mode selects remainder rather than quotient
Stimulus: Submit an unsigned remainder request using the same operands as the existing unsigned quotient case, chosen so the remainder is nonzero.
Support/witness path: 
Public observations: At completion, busy is low and done is high.; result equals the unsigned remainder for the accepted operands.
Forbidden: Do not require internal signals or implementation details.; Do not add another selector mode or an additional edge-case behavior to this case.

## Publica — incremento 3

Behavior: A signed remainder with a nonzero result has the sign of the dividend.
Coverage gap: Signed remainder (REM): the signed-remainder selector combination has no passing public-port witness.
Prerequisites: Signed quotient has a passing witness.; Unsigned remainder has a passing witness.; The suite observes a completed request through public busy, done, and result outputs.
New factor: Signed remainder selection.
Stimulus: A signed-remainder request with a negative dividend, positive nonzero divisor, and nonzero remainder.
Support/witness path: Direct request; observe its result through the public completion outputs. No additional support transaction is needed.
Public observations: The request completes with the signed remainder result.; The nonzero result has the dividend's sign.
Forbidden: Do not inspect or require internal divider state.; Do not add unrelated edge cases or exhaustive operand enumeration.

## Publica — incremento 4

Behavior: A signed quotient has a negative sign when its operands have opposite signs.
Coverage gap: Signed quotient with a positive dividend and a negative divisor.
Prerequisites: Signed quotient completion has a passing witness.; Signed division with a negative dividend and positive divisor has a passing witness.
New factor: Negative divisor in signed quotient sign handling.
Stimulus: Submit a signed quotient request with a positive, nonzero dividend and a negative, nonzero divisor, chosen so the quotient is nonzero.
Support/witness path: None; the quotient result is directly observable through the public result port.
Public observations: At completion, result is the negative quotient magnitude, with fractional magnitude discarded.
Forbidden: Do not require internal signals or hierarchy.; Do not add other operation modes, edge cases, or control behaviors to this case.


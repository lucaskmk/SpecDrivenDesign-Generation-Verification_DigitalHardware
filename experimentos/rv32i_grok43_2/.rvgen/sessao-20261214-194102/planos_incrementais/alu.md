## Publica — incremento 1

Behavior: result == 0 implies zero = 1
Coverage gap: zero result predicate
Prerequisites: ADD operation already witnessed
New factor: zero result predicate
Stimulus: ADD operation on operands that sum to zero
Support/witness path: 
Public observations: result exactly 0; zero asserted
Forbidden: any other op; non-zero result; different semantic factor

## Publica — incremento 2

Behavior: SUB produces a - b reduced mod 2^32 and asserts zero only when result exactly 0
Coverage gap: SUB operation class (op=0001) with borrow and non-zero result
Prerequisites: ADD class and zero-result predicate already witnessed
New factor: borrow generation on signed operands
Stimulus: SUB on large positive minus small positive that crosses zero boundary
Support/witness path: none
Public observations: result value; zero flag
Forbidden: any op other than 0001; shift-amount variation; sign-bit crossing for SLT/SRA

## Publica — incremento 3

Behavior: op selects bitwise transformation on (a,b) producing result and zero predicate
Coverage gap: logic operation class (AND/OR/XOR)
Prerequisites: ADD/SUB with zero/nonzero results already witnessed
New factor: bitwise logic op selection
Stimulus: AND operation on nonzero operands producing nonzero result
Support/witness path: 
Public observations: result value; zero flag
Forbidden: shift ops; comparisons; sign-bit crossing; shift-amount variation

## Publica — incremento 4

Behavior: op=1000 selects bitwise OR on (a,b) to produce result and zero predicate
Coverage gap: OR operation class
Prerequisites: logic class witnessed by AND; zero-result predicate witnessed by ADD
New factor: OR bitwise transformation
Stimulus: OR of two non-zero values that produce a non-zero result distinguishable from AND/XOR
Support/witness path: none required
Public observations: result equals a OR b; zero equals 0
Forbidden: any op outside 0-9; shift amount variation; sign-bit crossing; SUB borrow


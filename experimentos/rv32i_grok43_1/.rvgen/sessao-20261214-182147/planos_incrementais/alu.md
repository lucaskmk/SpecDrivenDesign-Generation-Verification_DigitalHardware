## Publica — incremento 1

Behavior: result equals zero produces zero='1' while flags remain correct
Coverage gap: zero flag assertion on result=0 for ADD
Prerequisites: basic ADD causal relation already witnessed
New factor: zero flag on result=0
Stimulus: ADD operation with operand pair that sums to zero
Support/witness path: none required
Public observations: result; zero
Forbidden: any other alu_op; shift amounts; comparisons; non-zero results

## Publica — incremento 2

Behavior: SUB produces correct difference with wraparound and correct flags
Coverage gap: Control class 0001 (SUB) causal relation result = a - b
Prerequisites: ADD with zero result already witnessed
New factor: subtraction instead of addition
Stimulus: SUB with pair that produces zero result while varying sign bit of b
Support/witness path: drive a and b for SUB zero case
Public observations: result == 0; zero == 1; less and lessu correct for operands
Forbidden: any op other than 0001; non-zero result; shift or logical ops

## Publica — incremento 3

Behavior: result equals bitwise AND of a and b; zero flag asserted when result is zero
Coverage gap: Control class 0010 (AND): causal relation result = a AND b
Prerequisites: ADD and SUB zero-result witnesses already passing; combinational drive of a/b/alu_op with public-port assertions on result/zero
New factor: bitwise AND operation selected by alu_op=0010
Stimulus: pairs differing only in bit 0, bit 15, and bit 31 independently, plus pair forcing result=0
Support/witness path: none required
Public observations: exact result value, zero=1 when result=0, less/lessu remain 0
Forbidden: any shift, SLT/SLTU, or untested alu_op; any internal signal; any non-public port

## Publica — incremento 4

Behavior: bitwise OR producing result, zero flag, and comparison flags
Coverage gap: Control class 0011 (OR): causal relation result = a OR b
Prerequisites: bitwise operation (AND already witnessed)
New factor: OR bitwise operation
Stimulus: pairs differing only in bit 0, bit 15, and bit 31 independently, plus zero-result pair
Support/witness path: 
Public observations: result; zero; less; lessu
Forbidden: shift amounts; signed/unsigned comparisons; multiple simultaneous ops


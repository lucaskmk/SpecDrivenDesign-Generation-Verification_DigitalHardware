## Publica — incremento 1

Behavior: reset assertion forces read_data1 and read_data2 to zero for any rs1/rs2
Coverage gap: reset forces both read ports to zero independent of rs1/rs2 values
Prerequisites: asynchronous active-high reset already witnessed to force read_data1=0
New factor: reset effect independent of register index selection
Stimulus: assert rst while driving nonzero rs1 and rs2 values
Support/witness path: none required
Public observations: read_data1==0x00000000; read_data2==0x00000000
Forbidden: any write_enable activity; non-reset read values; clock-edge writes

## Publica — incremento 2

Behavior: reset forces both read ports to zero even while write_enable asserted and clk edges occur
Coverage gap: reset precedence over concurrent write
Prerequisites: reset forcing reads zero independent of indices
New factor: reset precedence during attempted write
Stimulus: assert reset while toggling clk and holding write_enable=1 with nonzero rd and write_data
Support/witness path: reset already asserted and reads verified zero
Public observations: read_data1==0x00000000; read_data2==0x00000000
Forbidden: write to any index; nonzero read value

## Publica — incremento 3

Behavior: storage updates occur only on edges where write_enable = '1'
Coverage gap: write-enable control and observable storage update
Prerequisites: reset forces reads to zero independent of indices
New factor: write_enable asserted at rising edge
Stimulus: drive nonzero rd, alternate write_enable across consecutive rising edges while alternating distinguishable write_data constants
Support/witness path: reset assertion then deassertion
Public observations: read_data1 and read_data2 return the value written only after edges with write_enable=1; unchanged after edges with write_enable=0
Forbidden: any internal signal, any non-public port, any illegal instruction encoding

## Publica — incremento 4

Behavior: write to rd=0 with write_enable=1 leaves all observable reads unchanged and index 0 remains zero
Coverage gap: index-0 write suppression
Prerequisites: reset, write_enable control
New factor: rd index zero suppression on write
Stimulus: drive nonzero write_data while rd=0 and write_enable asserted on rising clock edge, then read index 0 and a nonzero index
Support/witness path: write_enable control sequence
Public observations: read_data1 and read_data2 remain zero for index 0; nonzero index unchanged
Forbidden: any internal signal, exhaustive operand enumeration, illegal encodings


## Publica — incremento 1

Behavior: read_data1/read_data2 return 0x00000000 when rs1/rs2 select index 0
Coverage gap: x0 protection (rs1/rs2 read of index 0 yields 0)
Prerequisites: rst deasserted (already witnessed by existing rst test)
New factor: rs1/rs2 selection of index 0
Stimulus: drive rs1 and rs2 to index 0 after reset deassertion, observe both read ports
Support/witness path: rst deassertion sequence from existing test
Public observations: read_data1 == 0x00000000 and read_data2 == 0x00000000
Forbidden: any write, any non-zero index, any reg_write assertion

## Publica — incremento 2

Behavior: write to rd=0 with reg_write=1 is ignored
Coverage gap: x0 protection on write
Prerequisites: reset asserted then deasserted, x0 reads zero
New factor: write attempt to x0
Stimulus: drive nonzero write_data to rd=0 while reg_write=1 after reset deassert, then read rs1=0 and rs2=0
Support/witness path: reset deassert sequence already witnessed
Public observations: read_data1 and read_data2 remain 0x00000000
Forbidden: any write to nonzero rd, any rs1/rs2 other than 0, any reg_write=0 during the focal write

## Publica — incremento 3

Behavior: write unique nonzero pattern to index 1 on rising clk with reg_write=1, then read same index on read_data1
Coverage gap: rd selection and write for non-zero index with subsequent rs1 read
Prerequisites: reset deasserted, x0 protection already witnessed
New factor: write to non-zero rd followed by matching rs1 read
Stimulus: drive reg_write=1, rd=1, write_data=distinct nonzero pattern, rising clk edge, then set rs1=1 with reg_write=0 and observe read_data1
Support/witness path: reset sequence already present in approved tests
Public observations: read_data1 equals written pattern after edge
Forbidden: any write to x0, any simultaneous rst assertion, any reg_write=0 during the write edge

## Publica — incremento 4

Behavior: preserve prior register values when reg_write=0 on rising clk edge
Coverage gap: reg_write disable
Prerequisites: reset deasserted, at least one nonzero write to a non-x0 register already performed and observed via rs1
New factor: reg_write control asserted low
Stimulus: write nonzero pattern to register 2 with reg_write=1, then attempt write of different pattern to same register with reg_write=0, then read via rs1
Support/witness path: prior rd-selection write test
Public observations: read_data1 remains the first pattern after the disabled write edge
Forbidden: any rs2 variation; x0 write; reset assertion; simultaneous same-index read/write timing


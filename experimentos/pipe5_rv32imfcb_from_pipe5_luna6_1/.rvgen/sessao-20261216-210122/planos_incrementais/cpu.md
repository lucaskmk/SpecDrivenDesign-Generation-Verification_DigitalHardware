## Publica — incremento 3

Behavior: A valid integer NOP does not assert data_write.
Coverage gap: Valid non-store NOPs must suppress external memory writes.
Prerequisites: Reset and fetch progress have public-port witnesses in the passing suite.
New factor: NOP store suppression
Stimulus: A sequential stream of legal integer no-op instructions supplied by an asynchronous instruction source.
Support/witness path: No separate support sequence is needed; the NOP stream itself exercises the focal behavior.
Public observations: Observe data_write and confirm it remains deasserted while the NOP stream passes through the memory interface.
Forbidden: Do not inspect internal signals or require hierarchy access.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.; Do not infer or assert internal pipeline validity.

## Publica — incremento 3

Behavior: A valid ADDI using x0 as its source produces the expected value in its destination register.
Coverage gap: ADDI immediate arithmetic: a computed result is not yet observed through the public interface.
Prerequisites: Asynchronous reset sets the public instruction address to zero and suppresses data writes.; The current suite witnesses that reset held across an edge prevents advancement, reset deassertion alone does not advance the PC, and the next rising edge advances fetch.; A valid NOP stream is witnessed to suppress data writes.
New factor: ADDI immediate arithmetic result
Stimulus: Use legal assembler-accepted source containing an ADDI from x0 to a nonzero integer register, followed by NOP support instructions and a word store of that register.
Support/witness path: Let the ADDI result reach the register file before the later store reads it. Use the store only to expose the result on the public data bus; do not count the support NOPs or store as newly covered behavior.
Public observations: A valid store transaction occurs.; The public store-data value equals the expected ADDI result.
Forbidden: Do not inspect internal signals or require a particular pipeline implementation detail.; Do not claim coverage of store address or width semantics, forwarding, other arithmetic operations, or other ISA classes from this case.; Do not use reserved, illegal, unallocated, or malformed instruction encodings.

## Publica — incremento 4

Behavior: Reasserting reset while a valid store is presented on the public data bus immediately suppresses the external write.
Coverage gap: Asynchronous reset asserted during an active MEM-stage store suppresses that pending store.
Prerequisites: Reset and startup behavior has a public-port witness.; A valid store transaction has a public-port witness.
New factor: Reset suppression of an active store.
Stimulus: Run a legal program containing a valid store, and assert asynchronous reset while that store is presented on the public MEM bus.
Support/witness path: Use a legal zero-source word store only to establish a publicly visible valid store transaction. Treat store execution as support, not newly covered behavior.
Public observations: The store is publicly visible before reset through data_write.; While reset is asserted, instr_addr is zero and data_write is low.
Forbidden: Do not inspect or require internal signals.; Do not require implementation-specific pipeline state or arbitrary hazard-control inputs.; Do not count the support store behavior as additional coverage.


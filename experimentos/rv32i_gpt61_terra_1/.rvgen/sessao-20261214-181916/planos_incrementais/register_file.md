## Publica — incremento 1

Behavior: Active reset forces rs2_data to zero without a clock edge.
Coverage gap: The second read output is zero during asynchronous reset.
Prerequisites: The passing suite witnesses reset forcing the first read output to zero.
New factor: Reset behavior of the second read output
Stimulus: Asynchronous reset while the second read port selects a nonzero register.
Support/witness path: None; the second read output directly witnesses the behavior.
Public observations: The second read output is zero while reset is asserted, without waiting for a clock edge.
Forbidden: Do not inspect internal state.; Do not count this case as evidence that previously populated registers are cleared.; Do not require exhaustive address enumeration.

## Publica — incremento 2

Behavior: The first read port returns the complete stored word selected by rs1_addr.
Coverage gap: Reading a populated nonzero register through rs1_data.
Prerequisites: The smoke test witnesses zero on rs1_data during reset, but not a nonzero read.; The approved case witnesses an enabled write to a nonzero register through rs2_data, followed by asynchronous reset of that output.
New factor: Nonzero stored-word read through the first read port.
Stimulus: A populated nonzero register selected by the first read port.
Support/witness path: Reset the component, populate one nonzero register using an enabled write, and confirm the stored word through the already witnessed second read port. Treat these actions as support, not new coverage.
Public observations: rs1_data equals the complete word stored in the selected register.
Forbidden: Use of internal signals or register arrays.; Exhaustive address or data enumeration.; Counting the support write or second-port read as newly covered behavior.

## Publica — incremento 3

Behavior: An enabled write targeting x0 must not change its zero value.
Coverage gap: Ignoring an enabled write to x0
Prerequisites: The passing suite witnesses reset, an enabled nonzero-register write, and reading the stored word through each public read port.
New factor: Write suppression for x0
Stimulus: An enabled write to x0 with nonzero data outside reset.
Support/witness path: Apply reset as setup, then attempt the write at a rising edge and select x0 on one read port. Reset and the read transaction are support, not newly covered behaviors.
Public observations: The selected read output is zero after the attempted write.
Forbidden: Do not inspect internals, enumerate registers or patterns, or add unrelated retention assertions.

## Publica — incremento 4

Behavior: A populated register remains cleared after reset is deasserted without a clock edge.
Coverage gap: Persistence of asynchronous register clearing after reset is deasserted.
Prerequisites: The passing suite witnesses a nonzero write and read on each read port, zero output during reset, and an ignored write to x0.
New factor: Reset clearing persists after deassertion.
Stimulus: A previously populated nonzero register is selected for reading across an asynchronous reset assertion and deassertion, with writing disabled.
Support/witness path: As support, reset the register file, write a nonzero value to one nonzero register, and confirm that value through a read port. Assert and deassert reset while the clock remains constant.
Public observations: After reset is deasserted and signals settle, the selected read output is zero.
Forbidden: Do not inspect internal state, enumerate registers, or count the support write and read as newly covered.


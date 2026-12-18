## Publica — incremento 1

Behavior: Reset deassertion alone does not change PC state.
Coverage gap: PC remains unchanged when asynchronous reset is deasserted before an active clock transition.
Prerequisites: The passing asynchronous-reset witness establishes instr_addr at the reset address.
New factor: PC stability on reset deassertion without an active clock transition.
Stimulus: Asynchronous reset release with the clock inactive and a legal non-redirecting instruction supplied at the reset vector.
Support/witness path: Reuse the passing reset assertion scenario to establish the reset address; then observe the public instruction address after reset release, before any active clock transition.
Public observations: instr_addr remains at the reset address after reset is deasserted.
Forbidden: Do not claim register clearing, instruction execution, or sequential PC advancement from this case.; Do not inspect internal signals or require implementation hierarchy.

## Publica — incremento 2

Behavior: Outside reset, a rising edge executing a supported, non-store, non-redirecting instruction advances the PC to the next sequential instruction address.
Coverage gap: Sequential PC advancement by four after a non-redirecting instruction
Prerequisites: The existing reset witnesses establish that the PC is zero and remains there when reset is released without a clock transition.; Use a legal RV32I instruction accepted by assemble_rv32i.
New factor: Sequential PC advancement by four on an active clock edge
Stimulus: A supported, non-store, non-redirecting instruction at the reset address, with a distinct instruction at the next sequential address.
Support/witness path: Use the established reset-to-zero state, supply the instruction at the current public instruction address, and observe the public instruction address across execution.
Public observations: Before execution, instr_addr identifies the current instruction.; After execution, instr_addr identifies the next sequential instruction.
Forbidden: Do not require or inspect internal signals or hierarchy.; Do not claim register-write, ALU-result, or memory behavior as newly covered.; Do not use unsupported or malformed instruction encodings.

## Publica — incremento 3

Behavior: A legal JAL instruction selects its J-type target as the next PC.
Coverage gap: JAL with a nonzero offset redirects the PC to PC+J
Prerequisites: Asynchronous reset establishes PC zero.; Sequential PC advancement after an instruction is witnessed.
New factor: JAL target selection
Stimulus: A legal JAL with a nonzero aligned forward target, without relying on a register value.
Support/witness path: None; the redirect is directly observable through instr_addr.
Public observations: instr_addr identifies the current instruction before execution.; After the JAL takes effect, instr_addr equals its PC-relative target.
Forbidden: Do not claim JAL link-register behavior from this case.; Do not inspect PC or any other internal signal.

## Publica — incremento 4

Behavior: A zero-offset JAL to x0 repeatedly preserves the current instruction address.
Coverage gap: The JAL x0,0 halt-loop edge: the PC remains at the same address across successive executions.
Prerequisites: Reset establishes the current fetch address.; JAL target redirection has a passing public-port witness.
New factor: Zero-offset JAL loop persistence.
Stimulus: A legal self-targeting JAL with x0 as its destination at the reset fetch address.
Support/witness path: No support instruction is needed. Reset establishes the fetch address; existing sequential-PC and JAL-target cases provide prerequisite evidence. Do not count those behaviors as newly covered.
Public observations: instr_addr remains at the halt instruction's address across successive executions.
Forbidden: Do not inspect internal PC or control signals.; Do not claim link-register behavior or other JAL offsets as newly covered.; Do not use illegal or malformed instruction encodings.


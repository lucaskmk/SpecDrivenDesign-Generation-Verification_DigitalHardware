## Publica — incremento 1

Behavior: With reset released and write enable active, read ports whose address matches the write address combinationally show the pending write data.
Coverage gap: Zero-latency write-through bypass: a pending write is visible on matching read ports before any storing edge (part of T5). The current suite only witnesses read outputs held at zero during reset. It has no witness for any non-zero data path.
Prerequisites: Reset drives all three read outputs to zero, which is witnessed by smoke_reset_clears_read_ports. No stored register state or clock edge is needed.
New factor: write-through bypass of pending write data
Stimulus: After an initial reset and its release, with the clock held stable, present an enabled pending write of a distinctive non-zero word to a non-zero register. All three read ports select that same register. No storing edge is applied.
Support/witness path: Support only: assert reset and then release it to reach a known state. The focal behavior is observed directly on the three read data outputs after a short combinational settle.
Public observations: Before any rising clock edge, rdata1, rdata2 and rdata3 each equal the pending write data bit for bit.
Forbidden: No rising clock edge and no claim about stored contents. Do not check write-enable deassertion, address mismatch, f0 behavior or reset priority over bypass. Do not sweep addresses or data patterns. Do not access internals.

## Publica — incremento 2

Behavior: An enabled write sampled at a rising clock edge is retained in the addressed register and read back with write enable deasserted.
Coverage gap: Synchronous storage (T1, T8, T10, T12): no passing witness shows that a value written at a rising clock edge remains readable once the bypass is inactive. The current suite witnesses only reset clearing and the pre-edge bypass, with the clock never rising.
Prerequisites: Reset drives the read ports to zero (passing smoke witness). A pending enabled write bypasses to matching read ports (passing isolated case).
New factor: Storage of the write data at a rising clock edge
Stimulus: From a released reset, present one enabled write of a nonzero word to a single ordinary nonzero register, with all read ports selecting that register. Apply one rising edge with inputs stable, return the clock low, then disable the write and observe the read ports.
Support/witness path: Support only: initialise the inputs and release reset, as already witnessed. The focal witness is the read on the public read ports after the write is disabled, which removes the bypass so the value can only come from stored state.
Public observations: After the edge and with write enable deasserted, rdata1, rdata2 and rdata3 each equal the written word.
Forbidden: No internal or hierarchical signal access. No claims about f0, destination isolation, other addresses, data-pattern sweeps, back-to-back writes, falling-edge or enable-pulse timing, or reset during a write. No input changes at the same instant as a clock edge.

## Publica — incremento 3

Behavior: A rising clock edge with write enable deasserted does not modify the addressed register.
Coverage gap: Write enable gating (T4): no witness shows that a rising clock edge with write enable deasserted leaves the addressed register unchanged.
Prerequisites: Reset clears the read ports (smoke test).; A value written with write enable asserted is stored at a rising edge and read back (lote-002-caso-01).
New factor: Write enable is deasserted at the rising edge.
Stimulus: After reset release, one register holds a known value. A different nonzero word is offered on the write data port with the write address and read addresses selecting that register, write enable stays deasserted, and one rising clock edge occurs.
Support/witness path: Support only: use the already witnessed reset release to establish the register's known zero content, or the already witnessed enabled write to establish a known nonzero content. Then observe the same register through the public read ports.
Public observations: With write enable deasserted, the read ports show the register's previous value before the rising edge, not the offered word.; After the rising edge, the read ports still show the previous value.
Forbidden: Access to internal signals or register storage; Asserting write enable during the focal rising edge; Sweeping all register addresses or data patterns; Adding reset-priority, partial-port bypass, f0 or write-isolation checks to this case; Changing inputs at the same simulation instant as a clock edge

## Publica — incremento 4

Behavior: f0 retains a nonzero word written at a rising clock edge, as an ordinary register.
Coverage gap: T12 and the f0 edge case: no witness shows that register f0 stores a written value and returns it from storage. The passing retention and write-gating cases use only a nonzero register, so an implementation that treats f0 as hardwired zero or ignores writes to it would pass.
Prerequisites: Already witnessed: reset drives the read ports to zero; a word written at a rising edge to a nonzero register is retained and read back with write enable low on all three ports.
New factor: The write destination is register f0.
Stimulus: After reset release, perform one enabled write of a nonzero word to f0 with stable inputs across a single rising edge. Then disable write enable and select f0 on all three read ports.
Support/witness path: The reset initialisation and single write-edge sequence are support only, reusing the already witnessed retention path. Disabling write enable removes the bypass, so the values read on the public ports can only come from the stored contents of f0.
Public observations: With write enable low after the storing edge, rdata1, rdata2 and rdata3 each equal the word written to f0.
Forbidden: No internal or hierarchical signal access. Do not add writes to other registers, destination isolation checks, distinct read addresses per port, reset pulses after the write, or multiple data patterns. Do not count bypass or general write retention as newly covered.


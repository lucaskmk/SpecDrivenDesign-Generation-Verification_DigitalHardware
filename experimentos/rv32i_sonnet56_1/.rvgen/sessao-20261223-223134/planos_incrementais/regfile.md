## Publica — incremento 1

Behavior: With reset released, an enabled write to a nonzero register is committed at the rising clock edge, and read port 1 then returns the full 32-bit written value when addressing that register.
Coverage gap: No witness that an enabled write to a nonzero register is committed and can be read back. The only current test observes a zero output during reset, so stored state is never shown. The other write, decode, data, x0, bypass and reset-clearing claims all depend on this behavior.
Prerequisites: Reset drives the read output to zero, which the current reset test witnesses. No other write-dependent behavior is required.
New factor: Synchronous write commit
Stimulus: Starting from a released reset, perform one enabled write of a distinguishable nonzero word to a single representative nonzero register, then read that same register through port 1 after the write has settled.
Support/witness path: As support only, assert and then release reset to establish a known state. Observe the committed value on port 1 by addressing the written register. The reset sequence is not counted as new coverage.
Public observations: After the write edge has settled, all 32 bits of rs1_data equal the value presented on rd_data for the write.
Forbidden: Do not access internal signals or storage. Do not add checks for read port 2, x0, write disable, pre-edge old value or no bypass, other registers being unchanged, multiple registers or data patterns, reset clearing stored values, or edge sensitivity. Do not use metavalues. Do not remove or weaken the existing reset test.

## Publica — incremento 2

Behavior: rs2_data asynchronously returns the stored value of the nonzero register selected by rs2_addr.
Coverage gap: Read selection on port 2 (T2, T3): no passing witness shows rs2_data returning a stored nonzero value selected by rs2_addr. The only port 2 address driven so far selects x0, and its output was never asserted.
Prerequisites: Passing witnesses already exist for reset to a known state and for an enabled write to a nonzero register, observed through port 1.
New factor: Read selection through port 2
Stimulus: After reset, store a distinguishable nonzero value in one nonzero register. With writing disabled and no further clock activity, change only the port 2 read address from the zero register to the written register, while the port 1 address stays fixed on the zero register.
Support/witness path: Support only: assert and release reset, then perform one enabled write using the already-witnessed write transaction. This setup does not count as new coverage.
Public observations: rs2_data reads zero while rs2_addr selects the zero register. After only rs2_addr changes and combinational settling, rs2_data equals the full written word. rs1_data stays zero throughout.
Forbidden: No internal signal or hierarchy access. No sweep over all addresses. No x0 write, write-enable gating, bypass or asynchronous-reset checks. No additional clock edge between the address change and the observation.

## Publica — incremento 3

Behavior: A rising clock edge with write enable deasserted does not modify the addressed nonzero register, even though the write port presents a value different from the stored one.
Coverage gap: Write enable deasserted (T6, write control row for we low on a rising edge): no evidence yet that a rising edge leaves a register unchanged when writing is not enabled.
Prerequisites: Already witnessed by the passing suite: reset gives a zero read on a nonzero register, an enabled write commits on a rising edge and is readable, and the read ports select stored registers by address.
New factor: Write enable deasserted at a rising edge
Stimulus: After the standard reset assertion and release, present a nonzero destination register and a nonzero data value on the write port with writing disabled, apply a rising clock edge, then read that same register.
Support/witness path: Reset establishes the known zero content of the destination, and a read port addressing that register observes it. No support write is needed, because the enabled-write path is already covered.
Public observations: The read port addressing the destination register still shows zero in all 32 bits after the rising edge has settled.
Forbidden: No internal signal or hierarchy access. No enabled write, write to x0, same-cycle bypass check, reset during operation, or address sweep as additional assertions. Do not treat the reset behavior as newly covered.

## Publica — incremento 4

Behavior: An enabled write addressed to x0 is ignored, so x0 keeps reading zero.
Coverage gap: T7 and the x0 edge case: no test applies an enabled write with register zero as destination and then shows that x0 still reads zero. The existing x0 reads never follow an attempted write to it.
Prerequisites: Already witnessed by passing tests: reset release, an enabled write committed on a rising edge to a nonzero register, stored-value readback on port 1, and port 2 address selection including a read of x0 before any write to it.
New factor: Write destination is register zero.
Stimulus: After reset is asserted and released, perform one enabled write of a nonzero word to x0 across a rising clock edge. Then disable writing, clear the write data, and read x0 on both read ports.
Support/witness path: Reset assertion and release establish the known state. The read ports, with both addresses selecting x0, are the public witness after the write edge. No other support write is needed.
Public observations: After the write edge has settled, rs1_data and rs2_data are both zero across all 32 bits while their addresses select x0.
Forbidden: Internal signals or hierarchy access; full readback or address sweeps; checking other registers for side effects; separate write-through bypass checks; reset assertion after the write; repeated writes or multiple data patterns.


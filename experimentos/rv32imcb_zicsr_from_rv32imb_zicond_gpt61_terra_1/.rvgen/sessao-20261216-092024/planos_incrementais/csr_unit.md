## Publica — incremento 1

Behavior: The read-only classification is deasserted when the address does not have the read-only class prefix.
Coverage gap: Read-only classification for an address outside the read-only address class.
Prerequisites: The passing suite witnesses asserted read-only classification for one read-only alias.
New factor: Deasserted read-only classification
Stimulus: Select an implemented writable CSR with no state-changing request.
Support/witness path: No support sequence is required; classification is directly observable.
Public observations: After combinational settling, csr_read_only is 0.
Forbidden: Do not inspect internal signals.; Do not treat CSR contents or existence classification as newly covered.; Do not require an instruction encoding.

## Publica — incremento 2

Behavior: An implemented CSR is reported as existing.
Coverage gap: Existence classification for an implemented CSR
Prerequisites: The passing suite witnesses read-only classification for a counter alias.; The passing suite witnesses writable classification for mscratch.
New factor: Implemented-address existence classification
Stimulus: Select mscratch with no write, trap, or MRET request.
Support/witness path: None needed; csr_exists directly exposes the focal behavior.
Public observations: csr_exists is 1 for mscratch.
Forbidden: Accessing implementation internals; Treating the existing point witnesses as a complete address sweep; Adding assertions for unrelated CSR behaviors

## Publica — incremento 3

Behavior: An unimplemented CSR address reports csr_exists as zero.
Coverage gap: Existence classification of an unimplemented CSR address
Prerequisites: The passing suite witnesses csr_exists as one for mscratch.; The passing suite witnesses both values of csr_read_only.
New factor: Unimplemented CSR address
Stimulus: Select an unimplemented CSR address in the same read-only classification class as mscratch.
Support/witness path: No state setup or support transaction is needed.
Public observations: After combinational settling, csr_exists is zero.
Forbidden: Do not inspect implementation internals.; Do not sweep addresses or add assertions for unrelated behaviors.; Do not use an instruction encoding as stimulus.

## Publica — incremento 4

Behavior: An unimplemented address returns zero on csr_read_data.
Coverage gap: Read data for an unimplemented CSR address
Prerequisites: The passing suite witnesses read-only classification for an implemented alias, writable classification and existence for mscratch, and nonexistence for a representative unimplemented address. It does not assert read data for that address.
New factor: Zero read data for an unimplemented address
Stimulus: Select the previously witnessed unimplemented CSR address with write and control requests inactive.
Support/witness path: None; the existing nonexistence test supplies the prerequisite witness.
Public observations: After combinational settling, csr_read_data is zero.
Forbidden: Require internal signals or implementation details.; Count classification already witnessed by the passing suite as new coverage.; Add unrelated assertions or address enumeration.


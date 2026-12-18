## Publica — incremento 1

Behavior: When reset is inactive and write enable is active, synchronous writes store the full 32-bit input data solely into the addressed non-zero general-purpose register without altering other registers.
Coverage gap: Synchronous write indexing and isolation across non-zero general-purpose registers (Strategy 2)
Prerequisites: Asynchronous reset clears read output to zero (test_reg_file_reset_output)
New factor: Synchronous write capture across distinct non-zero register addresses
Stimulus: From a cleared state with reset deasserted and write enable asserted, perform synchronous writes of distinct full-width non-zero data patterns to representative non-zero register indices covering single-bit address boundaries, adjacent indices, and the highest register index, while querying read port addresses across the register range.
Support/witness path: Support sequence asserts reset to establish a known cleared state and deasserts reset; each focal write applies a unique 32-bit pattern to a non-zero destination address with write enable active, and the read ports observe both the targeted register and untouched registers.
Public observations: rs1_data and rs2_data output the exact 32-bit written pattern when addressing each previously written non-zero register and continue outputting zero for unwritten registers.
Forbidden: Accessing internal register array signals or architecture hierarchy; Combining x0 write-ignore, write-enable disabled gating, or reset-during-write override in this case; Asserting on unrequested internal signals outside the declared entity ports

## Publica — incremento 2

Behavior: Register zero always reads zero on both read ports and ignores any write transactions targeting register zero.
Coverage gap: Hardwired-zero invariant for register zero
Prerequisites: Asynchronous reset initialization and synchronous write operation to non-zero registers already have passing witnesses.
New factor: Hardwired-zero enforcement on register zero
Stimulus: With reset inactive, perform write-enabled transactions targeting register zero using distinct non-zero data values, including boundary bit patterns, while addressing register zero on both read ports and keeping a representative non-zero register populated for interference checking.
Support/witness path: Support sequence releases asynchronous reset and writes one representative non-zero register to confirm isolation; focal behavior is observed solely through the two public read data ports when addressing register zero and the representative register.
Public observations: Both read data ports output zero whenever register zero is selected, regardless of write-enabled non-zero data directed to register zero, and the representative non-zero register retains its stored value.
Forbidden: Do not test internal register signals, do not enumerate multiple general-purpose registers beyond one representative isolation witness, do not test write-disable gating or reset override in this case, and do not include hex literals or test-step details.

## Publica — incremento 3

Behavior: When reset is inactive and write enable is deasserted, a synchronous update cycle targeting an already populated non-zero register with distinct write data must leave the targeted register unchanged.
Coverage gap: Write-enable gating (we = '0' preserving stored register state)
Prerequisites: Initial asynchronous reset output verified (test_reg_file_reset_output); Synchronous write capture and register isolation with write enable active verified (lote-001-caso-01)
New factor: Write-enable disabled gating
Stimulus: A representative non-zero general-purpose register holding a known non-zero value is targeted by a write-disabled transaction carrying a distinct candidate data value while reset remains inactive.
Support/witness path: Support sequence establishes a cleared state via reset and writes a known non-zero value into one representative non-zero register as a precondition; after the write-disabled focal transaction, public read ports select the targeted register to witness retention of the pre-existing value.
Public observations: rs1_data outputs the previously stored value when rs1_addr selects the targeted register after the write-disabled transaction; rs2_data outputs the previously stored value when rs2_addr selects the targeted register after the write-disabled transaction
Forbidden: Accessing internal register storage signals or DUT hierarchy; Combining falling-edge gating or asynchronous reset of non-zero state into the same case; Enumerating all 32 register indices or exhaustive data patterns

## Publica — incremento 4

Behavior: Asserting active-high reset asynchronously forces both read port outputs to zero and clears previously stored non-zero register contents so they remain zero after reset is deasserted.
Coverage gap: Asynchronous reset clearing of previously stored non-zero register state (rst control class)
Prerequisites: Synchronous write capture into non-zero registers (lote-001-caso-01.py); Asynchronous read observation of stored register values (lote-001-caso-01.py)
New factor: Asynchronous reset clearing of previously populated non-zero register state
Stimulus: A scenario class in which representative non-zero registers are first populated with distinguishable non-zero data and verified, after which active-high reset is asserted with write-enable inactive while the clock remains stationary, and then deasserted with write-enable inactive.
Support/witness path: Support sequence writes distinguishable non-zero values into representative non-zero registers and confirms those stored values on the read ports before applying reset; after reset assertion and subsequent release, reading those same register addresses on both read ports witnesses that the stored register state was cleared.
Public observations: While reset is asserted with a stationary clock, rs1_data and rs2_data both output zero for the previously populated register addresses.; After reset returns to inactive with write-enable disabled, rs1_data and rs2_data continue to output zero for the previously populated register addresses.
Forbidden: Do not access internal VHDL signals or storage arrays through hierarchy.; Do not combine reset assertion with active write-enable overriding in this case.; Do not exhaustively enumerate all thirty-two register addresses.


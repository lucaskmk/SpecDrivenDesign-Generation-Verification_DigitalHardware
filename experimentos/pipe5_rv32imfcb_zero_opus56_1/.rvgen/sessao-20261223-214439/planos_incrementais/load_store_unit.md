## Publica — incremento 1

Behavior: For an unsigned byte load, load_data carries the byte lane selected by the low address bits in its low eight bits, and all upper bits are zero even when bit seven of the selected byte is one.
Coverage gap: T1 load extension, unsigned byte class: LBU zero-extension of a selected byte whose top bit is set has no witness. The current suite only witnesses LB sign-extension at byte offset one.
Prerequisites: Byte lane selection at offset one from the aligned read word, already witnessed by smoke_signed_byte_load; Sign-extension of a selected byte with its top bit set, already witnessed by smoke_signed_byte_load
New factor: Zero-extension of the selected load byte
Stimulus: A valid unsigned byte load (LBU) with the same address offset, read word and store data as the existing signed byte load witness. Only the load extension selector changes from signed to unsigned, and the selected byte has its most significant bit set so that zero-extension and sign-extension give different results.
Support/witness path: None required: the component is combinational and load_data directly exposes the focal behavior.
Public observations: load_data equals the selected byte zero-extended to the full word, compared as an exact full-width value
Forbidden: Accessing internal signals or any port not declared in the entity; Using a clock or reset, since the entity declares neither; Using reserved or illegal funct3 encodings; Selecting a byte whose top bit is zero, which cannot distinguish zero-extension from sign-extension; Changing the byte lane, access size or access type relative to the existing witness; Adding assertions about stores, misalignment flags or halfword and word loads; Enumerating further offsets or data values; Removing or weakening the existing smoke test

## Publica — incremento 2

Behavior: An aligned signed halfword load at the upper halfword offset returns the upper 16 bits of the aligned read word, sign-extended to 32 bits, on load_data.
Coverage gap: T1 halfword load class: no passing test shows a halfword-sized access selecting a 16-bit slice of data_read_data into load_data. Existing witnesses cover only byte loads (signed and unsigned) at a single byte lane.
Prerequisites: Address-selected lane routing from data_read_data to load_data is witnessed by smoke_signed_byte_load.; Sign extension of a selected slice is witnessed by smoke_signed_byte_load.; Selection of the extension kind by funct3 is witnessed by unsigned_byte_load_zero_extends.
New factor: Halfword-wide slice selection for load data
Stimulus: Present one valid LH access with the load enable active and the store enable inactive, at an aligned address whose low two bits select the upper halfword. Use a read word whose four bytes are all distinct, whose two halfwords differ, and whose upper halfword has its sign bit set. Keep the store data unrelated to the read word.
Support/witness path: None required: the component is combinational and load_data directly exposes the focal behavior for a single set of inputs.
Public observations: load_data equals the sign extension to 32 bits of the upper halfword of data_read_data, compared as a full 32-bit vector.
Forbidden: Do not access internal signals or hierarchy.; Do not introduce a clock, a reset or any undeclared port.; Do not use reserved funct3 encodings.; Do not use a misaligned halfword address.; Do not add store, write-enable, misalignment-flag or bubble checks to this case.; Do not repeat the byte load cases with different literals.; Do not enumerate offsets, sizes or data values.

## Publica — incremento 3

Behavior: An aligned halfword store at the upper halfword offset places the low halfword of store_data in the low bits of data_write_data, with zero upper bits and no shifting or replication by byte offset.
Coverage gap: T2 store data packing: no test activates a store, so there is no witness that funct3 selects the low bits of store_data driven on data_write_data, zero-extended and independent of addr[1:0]. The three existing tests cover only load_data selection and extension.
Prerequisites: Halfword size decoding and the aligned upper halfword offset are already exercised on the load path by signed_halfword_load_upper_offset.; Combinational drive, settle and compare through public ports is already witnessed by smoke_signed_byte_load.
New factor: Store data packing into the low bits of data_write_data
Stimulus: A single valid, legal SH with only the store enable active, targeting an aligned address whose offset selects the upper halfword of the memory word. The source value has distinct bytes and a nonzero upper halfword, and differs from both the address and the memory read word, so that shifted, replicated, untruncated or wrongly sourced data is distinguishable.
Support/witness path: No preceding sequence is needed because the component is combinational. Support only: data_write asserted confirms that the observed data belongs to an accepted store transaction. This does not count as coverage of the full write-enable equation.
Public observations: data_write_data equals the zero-extended low halfword of store_data, positioned in the low bits despite the upper halfword offset; data_write is asserted, as support evidence that the store transaction is active
Forbidden: Accessing internal signals or hierarchy; Using a clock, a reset or any undeclared port; Using reserved, illegal or malformed funct3 encodings; Enumerating all sizes, offsets or data values; Including misaligned accesses, bubbles or simultaneous load and store enables in this case; Repeating load lane selection or extension checks; Expecting store data to be shifted or replicated according to the byte offset

## Publica — incremento 4

Behavior: A valid word store whose address is halfword-aligned but not word-aligned is classified as a misaligned store: store_misaligned is asserted and the memory write is suppressed.
Coverage gap: T4 alignment, write enable and flags: no existing case witnesses a misaligned access. The suite only shows data_write asserted for an aligned halfword store. store_misaligned is never observed, and neither is suppression of data_write for a faulting store.
Prerequisites: A valid aligned store asserts data_write, witnessed by halfword_store_upper_offset_low_bit_packing at byte offset two.; funct3 selects the access size on the store path, witnessed for the halfword size by halfword_store_upper_offset_low_bit_packing.
New factor: Store misalignment detection
Stimulus: Present a valid legal word store (SW) with the load enable inactive and an effective address at byte offset two within its aligned word. Relative to the approved halfword store at the same offset, only the access size changes, so an address that was legal for a halfword becomes misaligned for a word. Hold all other inputs at defined values.
Support/witness path: No support sequence is needed: the component is combinational and the focal behavior is directly observable on store_misaligned and data_write. The approved aligned halfword store at the same offset is the accepted-write contrast and does not need to be repeated.
Public observations: store_misaligned is asserted; data_write is deasserted
Forbidden: Do not use reserved, illegal, unallocated or malformed funct3 encodings.; Do not assert mem_read and mem_write simultaneously.; Do not add misaligned load, bubble, address pass-through, width decoding or statelessness checks to this case.; Do not repeat the load lane, load extension or store data packing assertions already covered.; Do not enumerate offsets, sizes or enable combinations.; Do not access internal signals or undeclared ports, and do not assume a clock or reset.


## Publica — incremento 1

Behavior: For an active load with funct3 = "000" (LB), data_width must be "00" (byte width).
Coverage gap: data_width encoding for a valid load operation (LB) is not observed by the current suite
Prerequisites: C_load control class (is_load = '1', is_store = '0') is already witnessed by the existing LB test.; funct3 = "000" (LB) is already witnessed by the existing LB test.; The existing LB test drives a valid load with addr = 0x00001003 and read_data = 0x807F01FE.
New factor: data_width encoding for LB
Stimulus: Drive the same active load tuple as the existing LB high-lane test: is_load = '1', is_store = '0', funct3 = "000", addr = 0x00001003, read_data = 0x807F01FE, store_data_in = 0xA5C31E0F. Observe data_width.
Support/witness path: The existing test test_lb_sign_extend_high_byte_lane already establishes that this tuple is an active LB load and that load_data = 0xFFFFFF80. That test is the support witness for the control and funct3 prerequisites.
Public observations: data_width = "00"
Forbidden: Do not assert load_data in this case; it is already covered by the support witness and is not the focal behavior.; Do not assert store_data_out; it is not the focal behavior.; Do not change addr, read_data, store_data_in, is_load, is_store, or funct3 from the support tuple; only observe the previously unobserved output data_width.

## Publica — incremento 2

Behavior: When neither control input is asserted, the component must output load_data = 0, store_data_out = 0, and data_width = byte width, independent of addr, read_data, store_data_in, and funct3.
Coverage gap: Inactive output tuple for the C_idle control class (neither is_load nor is_store asserted) is not witnessed.
Prerequisites: None; the component is purely combinational and the existing tests establish that outputs are observable after settling.
New factor: Inactive control class C_idle
Stimulus: Present an input tuple with both control inputs deasserted, using a valid load funct3 and arbitrary values on addr, read_data, and store_data_in, then observe the inactive output tuple.
Support/witness path: The existing LB tests establish the combinational observation method and that outputs settle after a short delay; reuse that method but change only the control class to C_idle.
Public observations: load_data equals zero, store_data_out equals zero, data_width equals byte width.
Forbidden: Do not assert any active load or store data transformation; do not vary addr, read_data, or store_data_in to test lane selection or extension; do not use reserved funct3 as the focal behavior.

## Publica — incremento 3

Behavior: For an active store (is_load='0', is_store='1', funct3='000' = SB), store_data_out equals store_data_in unchanged and data_width encodes byte width ('00').
Coverage gap: The store control class (C_store) has no public-port witness: with is_load='0' and is_store='1' and a valid store funct3, the component must drive store_data_out = store_data_in bit-for-bit and report the matching data_width. No existing test asserts any store output.
Prerequisites: C_load control class and LB funct3 are already witnessed (test_lb_sign_extend_high_byte_lane, test_lb_load_reports_byte_data_width).; C_idle inactive tuple is already witnessed (test_idle_control_outputs_inactive_tuple).; No prior store witness exists; the store control class is established by this case's own stimulus (support), not counted as newly covered.
New factor: store data pass-through (store_data_out = store_data_in) under the store control class
Stimulus: Present a single active store tuple: is_load deasserted, is_store asserted, funct3 selecting the byte-width store, an arbitrary aligned store address, an arbitrary 32-bit store_data_in, and an arbitrary read_data; allow the combinational outputs to settle.
Support/witness path: Drive is_load='0', is_store='1', funct3='000' (SB) with a representative store_data_in and an arbitrary addr/read_data; this is the shortest support tuple that makes the store path active so store_data_out and data_width become observable.
Public observations: store_data_out equals the driven store_data_in bit-for-bit (no shift, mask, or byte placement).; data_width reports byte width ('00') for the SB encoding.; load_data reads as 0x00000000 (load path inactive).
Forbidden: Do not read or assert any internal signal, register, or memory; use only the declared ports addr, store_data_in, read_data, funct3, is_load, is_store, load_data, store_data_out, data_width.; Do not require a clock, reset, or any sequential behavior; the component is purely combinational.; Do not assert load_data lane/extension results or halfword/word store widths in this case; those are separate semantic factors.; Do not enumerate multiple store_data_in values or multiple store addresses; one representative tuple suffices for the pass-through focal behavior.

## Publica — incremento 4

Behavior: For an active load with funct3 selecting LBU, load_data must place the selected byte in bits 7:0 and zero-fill bits 31:8.
Coverage gap: Zero-extension mode for a byte load (LBU) on a byte lane whose selected byte has bit 7 set, distinguishing it from sign extension (LB).
Prerequisites: C_load control class (is_load=1, is_store=0) is witnessed by test_lb_sign_extend_high_byte_lane.; Byte lane selection for addr(1 downto 0)=11 is witnessed by test_lb_sign_extend_high_byte_lane.; The support tuple with addr low bits selecting the high byte lane and read_data whose high byte has bit 7 set is witnessed by test_lb_sign_extend_high_byte_lane.
New factor: Zero extension of the selected byte for LBU.
Stimulus: Present an active load tuple: is_load asserted, is_store deasserted, funct3 selecting LBU, an address whose low two bits select the high byte lane, and a read_data word whose high byte has bit 7 set.
Support/witness path: Reuse the input tuple from test_lb_sign_extend_high_byte_lane (active load, high byte lane, read_data high byte with bit 7 set) and change only funct3 to LBU; no additional support sequence is needed.
Public observations: load_data(7 downto 0) equals the selected high byte.; load_data(31 downto 8) is all zeros.
Forbidden: Do not assert data_width or store_data_out.; Do not change addr, read_data, or control inputs from the reused support tuple.; Do not use internal signals or hierarchy.; Do not test other byte lanes, halfword lanes, word loads, stores, or inactive control classes.


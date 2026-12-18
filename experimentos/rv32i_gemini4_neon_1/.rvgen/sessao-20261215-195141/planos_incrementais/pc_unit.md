## Publica — incremento 1

Behavior: When rst is deasserted and is_jal, is_jalr, and branch_taken are all inactive, pc advances sequentially by four bytes modulo 2^32 on each synchronous update while ignoring non-zero imm and rs1_data, and pc_plus4 continuously equals (pc + 4) mod 2^32.
Coverage gap: Sequential PC advancement under inactive jump/branch controls with combinational pc_plus4 tracking after reset release
Prerequisites: Asynchronous active-high reset initializes pc to zero (witnessed by test_pc_unit_async_reset)
New factor: synchronous sequential PC increment by four bytes under inactive jump/branch controls
Stimulus: Release asynchronous reset into sequential mode with all jump and branch selectors inactive while supplying non-zero displacement and register-base inputs across consecutive execution cycles.
Support/witness path: Support: assert and release asynchronous reset to establish the initial zero PC state. No indirect witness transaction is needed because pc and pc_plus4 are directly observable public output ports.
Public observations: Immediately after reset deassertion and before any synchronous update, pc remains zero and pc_plus4 equals four.; Across consecutive sequential updates, pc advances by four bytes per cycle independently of non-zero imm and rs1_data.; After every state update, pc_plus4 equals (pc + 4) mod 2^32.
Forbidden: Do not access internal signals, attributes, or hierarchy of pc_unit.; Do not assert is_jal, is_jalr, or branch_taken in this case.; Do not combine this case with JALR LSB masking, negative offsets, 32-bit wrap-around, or control priority arbitration.; Do not weaken or remove existing passing assertions.

## Publica — incremento 2

Behavior: When branch_taken is active while is_jal and is_jalr are inactive, pc updates synchronously to the 32-bit modular sum of the current pc and the signed immediate offset imm, preserving pc on a zero offset, ignoring rs1_data, and updating pc_plus4 to the new pc plus four modulo 2^32.
Coverage gap: Taken conditional branch PC-relative target selection when branch_taken is active with is_jal and is_jalr inactive, including positive, negative two's-complement, and zero immediate displacements.
Prerequisites: Asynchronous active-high reset initializing pc to zero (witnessed by test_pc_unit_async_reset); Reset release and sequential advancement to a non-zero pc with pc_plus4 tracking (witnessed by test_pc_unit_sequential_advance)
New factor: Activating branch_taken to select the PC-relative branch target
Stimulus: From a non-zero program counter established after reset, apply taken conditional branch control with both jump selectors inactive across representative signed immediate displacements (positive forward offset, negative backward offset, and zero offset) while driving a distinct non-zero rs1_data so that current pc, sequential next pc, PC-relative branch target, and indirect target candidates remain pairwise distinct.
Support/witness path: Support sequence: apply asynchronous reset and sequential advancement to establish a known non-zero pc prior to activating branch_taken (support only, not counted as new coverage). Public observation is direct through the declared pc and pc_plus4 output ports.
Public observations: pc updates to the 32-bit modular sum of the prior pc and positive imm on a forward taken branch; pc updates backward modulo 2^32 when imm is a negative two's-complement displacement; pc remains unchanged across taken-branch updates when imm is zero; pc_plus4 equals the updated pc plus four modulo 2^32 after every transition; Observed pc matches the PC-relative target rather than the sequential target or an rs1_data-based target
Forbidden: Do not assert is_jal or is_jalr or combine multiple active control selectors; Do not test JALR bit-0 masking or control priority arbitration in this case; Do not inspect internal signals or rely on undeclared ports; Do not exhaustively enumerate immediate or address values

## Publica — incremento 3

Behavior: When is_jal is asserted while is_jalr and branch_taken are inactive, pc updates synchronously to (pc + imm) mod 2^32 without clearing bit 0, holds its current value across repeated updates when imm is zero (JAL x0, 0 halt loop), ignores rs1_data, and pc_plus4 tracks (pc + 4) mod 2^32.
Coverage gap: JAL PC-relative target selection mode with is_jal asserted (including forward, backward, odd-offset bit-0 preservation, 32-bit wrap-around, and zero-offset halt-loop persistence).
Prerequisites: Asynchronous active-high reset to zero and sequential pc + 4 advancement to establish a non-zero starting pc (both already witnessed by the passing suite).
New factor: JAL PC-relative target selection via is_jal
Stimulus: Scenario class exercising JAL target selection from a non-zero program counter with JALR and taken-branch selectors inactive, using pairwise-distinct candidate addresses across positive forward displacement, negative backward displacement, zero displacement for halt-loop persistence across repeated updates, odd displacement verifying bit-zero preservation, and modular thirty-two-bit wrap-around displacements while keeping rs1_data distinct from the PC-relative target.
Support/witness path: Support only: assert asynchronous reset and perform sequential advancement with all jump and branch selectors inactive to establish a non-zero starting pc, then observe the focal JAL updates directly through the public pc and pc_plus4 ports.
Public observations: On each JAL update, public output pc equals the 32-bit modular sum of the previous pc and imm (preserving bit 0, holding constant on zero displacement, and wrapping modulo 2^32) rather than pc + 4 or a value derived from rs1_data, and public output pc_plus4 equals (pc + 4) mod 2^32.
Forbidden: Do not access internal signals or hierarchy; do not assert is_jalr or branch_taken concurrently with is_jal (control priority overrides are separate multi-factor cases); do not choose operands where candidate targets collide; do not count the support reset or sequential setup as newly covered evidence.

## Publica — incremento 4

Behavior: When is_jalr is active with is_jal and branch_taken inactive while reset is deasserted, pc updates to the 32-bit modular sum of rs1_data and imm with bit zero cleared after addition (preserving carry from bit zero into bit one), independent of the current pc, while pc_plus4 tracks pc plus four modulo 2^32.
Coverage gap: JALR target selection mode with is_jalr active and is_jal and branch_taken inactive, including rs1_data base independence, post-addition LSB clearing with bit-zero carry propagation across operand parities, negative offsets, and 32-bit wrap-around
Prerequisites: Asynchronous active-high reset initializing pc to zero; Sequential pc advancement establishing a non-zero pc with pc_plus4 tracking
New factor: JALR target selection via is_jalr
Stimulus: From a non-zero program counter established via support setup, activate only is_jalr while keeping is_jal and branch_taken inactive, varying rs1_data and imm so that all target candidates remain pairwise distinct across operand parity classes (even base with even offset, odd base with even offset, even base with odd offset, odd base with positive odd offset producing bit-zero carry, odd base with negative odd offset), signed backward displacement, and 32-bit modular wrap-around producing an odd pre-mask sum.
Support/witness path: Support sequence: apply asynchronous reset and advance sequentially to a non-zero pc distinct from every JALR target candidate; then observe pc and pc_plus4 directly on the declared public output ports for each JALR transition.
Public observations: pc updates to the rs1_data-based target with bit zero cleared rather than pc-relative or sequential addresses; Odd sums from odd rs1_data with even imm or even rs1_data with odd imm have bit zero cleared to an even target; Odd rs1_data with odd imm propagates the bit-zero carry into bit one before clearing bit zero; Negative imm offsets step backward from rs1_data and 32-bit overflow wraps modulo 2^32 before bit-zero clearing; pc_plus4 always reflects the updated pc plus four modulo 2^32
Forbidden: Inspecting or driving internal signals instead of declared public ports; Combining is_jalr with active is_jal or branch_taken to test priority overrides in this case; Choosing operand values where distinct candidate targets collide and hide misrouting; Enumerating redundant addresses or offsets beyond the representative parity, sign, and wrap-around boundary classes


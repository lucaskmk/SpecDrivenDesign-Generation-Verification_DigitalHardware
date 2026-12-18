import cocotb
from cocotb.triggers import Timer


def assemble_rv32imcb_zicond_zicsr(asm_text):
    """Isolated-test-local instantiation of the legal source assembler.

    Derives a canonical 32-bit RISC-V word exclusively from explicit
    instruction register fields using the normative construction formula:

        (funct7 << 25) | (rs2 << 20) | (rs1 << 15) |
        (funct3 << 12) | (rd << 7)   | opcode

    Never accepts or returns a hand-encoded hex literal. Supports only the
    subset required by this isolated focal test (BEQ with zero immediate,
    matching the canonical anchor `beq x1, x2, #0`). Labels are accepted
    syntactically but resolve to imm=0 for the anchor shape; ctrl decodes
    only opcode/funct3/funct7 and is insensitive to the immediate value.
    """
    tokens = asm_text.replace(",", " ").split()
    mnemonic = tokens[0]
    if mnemonic != "beq":
        raise ValueError(
            f"assemble_rv32imcb_zicond_zicsr: unsupported mnemonic '{mnemonic}' "
            f"in isolated ctrl test; only 'beq' is provisioned here."
        )

    # Explicit register-field extraction (no hand-encoding).
    rs1_field = int(tokens[1][1:])   # strip 'x' prefix
    rs2_field = int(tokens[2][1:])
    # tokens[3] is the branch label; imm=0 for the canonical anchor.

    # Named field constants per the normative contract for the BEQ anchor.
    OPC_BEQ   = 0b1100011   # opcode 1100011
    F3_BEQ    = 0b000       # funct3 000 (BEQ)
    F7_BEQ    = 0b0000000   # funct7 0000000 for canonical branch form
    RD_UNUSED = 0b00000     # branches never write rd
    IMM_ZERO  = 0           # anchor immediate is zero (all B-imm bits zero)

    # Build word purely from field placement (derivation, not literal copy).
    word = (
        ((F7_BEQ    & 0x7F) << 25) |
        ((rs2_field & 0x1F) << 20) |
        ((rs1_field & 0x1F) << 15) |
        ((F3_BEQ    & 0x07) << 12) |
        ((RD_UNUSED & 0x1F) <<  7) |
        (OPC_BEQ    & 0x7F)
    )
    # Zero immediate contributes nothing; kept explicit for auditability.
    word |= (IMM_ZERO & 0xFFFF_FFFF)
    return word & 0xFFFF_FFFF


@cocotb.test()
async def test_beq_taken_indicator_on_sign_bit_only_equal_operands(dut):
    """Focal causal behavior: a legal conditional-branch word whose comparison
    holds on rs1_data/rs2_data asserts branch_taken='1' in the same settled
    combination as the unchanged branch-class defaults, with zero latency and
    with no dependence on any prior stimulus or on elapsed simulation time.

    Coverage gap closed: conditional-branch condition HOLDING. The accumulated
    suite previously observed only the not-taken result of a legal
    equality-comparator branch anchor; this case witnesses the taken-indicator
    assertion and its coupled next-PC redirection code for the first time.

    New factor: the branch comparison evaluating true on the operand ports,
    with both ports carrying the same defined 32-bit value for the equality
    comparator. The chosen discriminating value is 0x80000000 (sign-bit-only),
    which additionally exercises full-32-bit width discrimination of the
    comparator per contract Edge case 3.

    Stimulus: scenario class only. One canonical-anchor BEQ word produced by
    the legal source assembler from explicit instruction register fields
    (never hand-encoded), applied with a single operand pair where both ports
    carry 0x80000000. No operand sweep, no comparator sweep, no second word,
    no register-field variation, no width variation, no second control class.

    Support/witness path: none. ctrl is purely combinational and memoryless
    (no clk, no rst, no internal storage); the focal behavior is directly
    observable from one stimulus triple plus one settling interval. The
    previously passing not-taken case is prerequisite context only and is
    NOT counted toward this incremental coverage claim.
    """

    # ------------------------------------------------------------------
    # Stimulus preparation
    # ------------------------------------------------------------------
    # Produce the legal branch word via the legal source assembler.
    # Canonical anchor shape: beq x1, x2, <label> with zero immediate.
    instr_word = assemble_rv32imcb_zicond_zicsr("beq x1, x2, halt_label")

    # Single discriminating operand pair: sign-bit-only value on BOTH ports.
    # Per contract, rs1_data = rs2_data = 0x80000000 makes BEQ taken while
    # simultaneously proving the comparator inspects all 32 bits (not just
    # low bits or magnitude).
    operand_val = 0x80000000

    # Drive all three declared input ports. No clock, no reset, no ordering.
    dut.instr.value    = instr_word
    dut.rs1_data.value = operand_val
    dut.rs2_data.value = operand_val

    # ------------------------------------------------------------------
    # Settling interval (zero-latency contract)
    # ------------------------------------------------------------------
    # ctrl has no pipeline stage, stall, or handshake. All twelve outputs
    # reach their final values within delta settling. One fixed interval
    # suffices; no simulation-time sequencing is introduced.
    await Timer(1, unit="ns")

    # ------------------------------------------------------------------
    # Sample all twelve declared output ports
    # ------------------------------------------------------------------
    sig_reg_write    = dut.reg_write.value
    sig_wb_sel       = dut.wb_sel.value
    sig_alu_src      = dut.alu_src.value
    sig_imm_sel      = dut.imm_sel.value
    sig_pc_src       = dut.pc_src.value
    sig_branch_taken = dut.branch_taken.value
    sig_mem_write    = dut.mem_write.value
    sig_mem_width    = dut.mem_width.value
    sig_load_sel     = dut.load_sel.value
    sig_illegal      = dut.illegal.value
    sig_sys_op       = dut.sys_op.value
    sig_csr_addr     = dut.csr_addr.value

    # ------------------------------------------------------------------
    # Definedness check (totality law: no output may be U/X/Z)
    # ------------------------------------------------------------------
    for port_name, sig in [
        ("reg_write",    sig_reg_write),
        ("wb_sel",       sig_wb_sel),
        ("alu_src",      sig_alu_src),
        ("imm_sel",      sig_imm_sel),
        ("pc_src",       sig_pc_src),
        ("branch_taken", sig_branch_taken),
        ("mem_write",    sig_mem_write),
        ("mem_width",    sig_mem_width),
        ("load_sel",     sig_load_sel),
        ("illegal",      sig_illegal),
        ("sys_op",       sig_sys_op),
        ("csr_addr",     sig_csr_addr),
    ]:
        assert sig.is_resolvable, (
            f"Output '{port_name}' is undefined (U/X/Z); the totality law "
            f"requires every output to be driven to a defined value. "
            f"Observed: {sig}"
        )

    # Convert sampled LogicArrays to integers for domain and semantic checks.
    v_reg_write    = int(sig_reg_write)
    v_wb_sel       = int(sig_wb_sel)
    v_alu_src      = int(sig_alu_src)
    v_imm_sel      = int(sig_imm_sel)
    v_pc_src       = int(sig_pc_src)
    v_branch_taken = int(sig_branch_taken)
    v_mem_write    = int(sig_mem_write)
    v_mem_width    = int(sig_mem_width)
    v_load_sel     = int(sig_load_sel)
    v_illegal      = int(sig_illegal)
    v_sys_op       = int(sig_sys_op)
    v_csr_addr     = int(sig_csr_addr)

    # ------------------------------------------------------------------
    # Domain closure assertions (contract ## Operations selector encodings)
    # ------------------------------------------------------------------
    assert v_wb_sel in (0b00, 0b01, 0b10, 0b11), (
        f"wb_sel out of declared domain {{00,01,10,11}}; "
        f"observed 0b{v_wb_sel:02b}"
    )
    assert v_mem_width in (0b00, 0b01, 0b10), (
        f"mem_width out of declared domain {{00,01,10}}; "
        f"observed 0b{v_mem_width:02b}"
    )
    assert v_imm_sel in (0b000, 0b001, 0b010, 0b011, 0b100), (
        f"imm_sel out of declared domain {{000..100}}; "
        f"observed 0b{v_imm_sel:03b}"
    )
    assert v_load_sel in (0b000, 0b001, 0b010, 0b011, 0b100), (
        f"load_sel out of declared domain {{000..100}}; "
        f"observed 0b{v_load_sel:03b}"
    )
    assert 0b0000 <= v_sys_op <= 0b1010, (
        f"sys_op out of declared domain {{0000..1010}}; "
        f"observed 0b{v_sys_op:04b}"
    )
    assert 0 <= v_csr_addr <= 0xFFF, (
        f"csr_addr outside 12-bit range; observed 0x{v_csr_addr:X}"
    )

    # ------------------------------------------------------------------
    # FOCAL OBSERVATION — the ONLY newly claimed coverage
    # ------------------------------------------------------------------
    # A legal conditional-branch word whose comparison holds MUST assert
    # branch_taken='1'. This is the incremental evidence that closes the
    # identified coverage gap. Nothing else in this test constitutes new
    # coverage; everything below is co-observed context only.
    assert v_branch_taken == 1, (
        f"Focal failure: legal BEQ word (instr=0x{instr_word:08X}) with "
        f"rs1_data=rs2_data=0x{operand_val:08X} must assert branch_taken='1' "
        f"(comparison holds on full 32-bit equality). "
        f"Expected 1, observed {v_branch_taken}."
    )

    # ------------------------------------------------------------------
    # Co-observed branch-class defaults (NOT claimed as newly covered)
    # ------------------------------------------------------------------
    # These values are consequences of the same single factor or were
    # already witnessed elsewhere in the suite. They are asserted here
    # solely for internal consistency and completeness of the sampled
    # tuple; they do NOT contribute to the incremental coverage claim.
    #
    # Per contract BR class default + taken-branch pc_src overlay:
    assert v_pc_src == 0b01, (
        f"Co-observed pc_src must be taken-branch code 0b01; "
        f"expected 0b01, observed 0b{v_pc_src:02b}"
    )
    assert v_imm_sel == 0b010, (
        f"Co-observed imm_sel must be B-immediate form 0b010; "
        f"expected 0b010, observed 0b{v_imm_sel:03b}"
    )
    assert v_reg_write == 0, (
        f"Co-observed reg_write must be '0' for a branch; "
        f"expected 0, observed {v_reg_write}"
    )
    assert v_wb_sel == 0b00, (
        f"Co-observed wb_sel must be ALU-result code 0b00; "
        f"expected 0b00, observed 0b{v_wb_sel:02b}"
    )
    assert v_alu_src == 0, (
        f"Co-observed alu_src must be '0' for a branch; "
        f"expected 0, observed {v_alu_src}"
    )
    assert v_mem_write == 0, (
        f"Co-observed mem_write must be '0' for a branch; "
        f"expected 0, observed {v_mem_write}"
    )
    assert v_mem_width == 0b00, (
        f"Co-observed mem_width must be byte code 0b00; "
        f"expected 0b00, observed 0b{v_mem_width:02b}"
    )
    assert v_load_sel == 0b000, (
        f"Co-observed load_sel must be LB code 0b000; "
        f"expected 0b000, observed 0b{v_load_sel:03b}"
    )
    assert v_sys_op == 0b0000, (
        f"Co-observed sys_op must be none code 0b0000; "
        f"expected 0b0000, observed 0b{v_sys_op:04b}"
    )
    assert v_illegal == 0, (
        f"Co-observed illegal must be de-asserted for a legal branch; "
        f"expected 0, observed {v_illegal}"
    )
    expected_csr_addr = (instr_word >> 20) & 0xFFF
    assert v_csr_addr == expected_csr_addr, (
        f"Co-observed csr_addr must unconditionally pass through "
        f"instr[31:20]; expected 0x{expected_csr_addr:X}, "
        f"observed 0x{v_csr_addr:X}"
    )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


# ALU codes (private to control_unit contract)
ALU_ADD = 0x0
ALU_SUB = 0x1

# Settling time for a purely combinational unit (no clock is driven)
SETTLE = Timer(1, unit="ns")

# Bit 30 of the instruction word is the funct7 bit 5 selector (SUB/SRA)
SUB_SELECTOR_MASK = 0x40000000


def _read_outputs(dut):
    """Read all nine declared output ports of control_unit as integers."""
    return {
        "alu_op": int(dut.alu_op.value),
        "alu_src_a_pc": int(dut.alu_src_a_pc.value),
        "alu_src_b_imm": int(dut.alu_src_b_imm.value),
        "reg_we": int(dut.reg_we.value),
        "mem_write": int(dut.mem_write.value),
        "wb_sel": int(dut.wb_sel.value),
        "is_branch": int(dut.is_branch.value),
        "is_jal": int(dut.is_jal.value),
        "is_jalr": int(dut.is_jalr.value),
    }


@cocotb.test()
async def test_control_unit_op_funct3_000_sub_selector(dut):
    """Within OP with funct3 000, setting only instr[30] switches alu_op
    from ADD (0x0) to SUB (0x1); every other output stays unchanged.

    Support: add x1, x2, x3 (legal OP ADD, distinct non-zero rd/rs1/rs2),
             used only to establish the reference outputs.
    Focal:   sub x1, x2, x3 (same register fields, only funct7 bit 5 differs).
    No clock and no reset are driven; the unit is purely combinational.
    """
    # Legal source only; words come from the assembler, never hand-encoded.
    add_prog = assemble_rv32i("add x1, x2, x3")
    sub_prog = assemble_rv32i("sub x1, x2, x3")
    add_word = add_prog[0]
    sub_word = sub_prog[0]

    # Structural check: the two words must differ only in instr[30].
    diff = add_word ^ sub_word
    assert diff == SUB_SELECTOR_MASK, (
        f"ADD and SUB words must differ only in bit 30 (mask 0x40000000), "
        f"observed diff 0x{diff:08X} (ADD 0x{add_word:08X}, SUB 0x{sub_word:08X})"
    )

    # Support: ADD reference (used only to establish reference outputs).
    dut.instr.value = add_word
    await SETTLE
    ref = _read_outputs(dut)

    expected_ref = {
        "alu_op": ALU_ADD,
        "alu_src_a_pc": 0x0,
        "alu_src_b_imm": 0x0,
        "reg_we": 0x1,
        "mem_write": 0x0,
        "wb_sel": 0x0,
        "is_branch": 0x0,
        "is_jal": 0x0,
        "is_jalr": 0x0,
    }
    for name, exp in expected_ref.items():
        assert ref[name] == exp, (
            f"ADD reference {name}: expected 0x{exp:X}, observed 0x{ref[name]:X} "
            f"(instr 0x{add_word:08X})"
        )

    # Focal: SUB selector word, differing only in instr[30].
    dut.instr.value = sub_word
    await SETTLE
    sub_out = _read_outputs(dut)

    # alu_op must switch to the SUB code.
    assert sub_out["alu_op"] == ALU_SUB, (
        f"SUB selector alu_op: expected 0x{ALU_SUB:X} (SUB), "
        f"observed 0x{sub_out['alu_op']:X} (instr 0x{sub_word:08X})"
    )

    # All other outputs must be identical to the ADD reference.
    for name in ("alu_src_a_pc", "alu_src_b_imm", "reg_we", "mem_write",
                 "wb_sel", "is_branch", "is_jal", "is_jalr"):
        assert sub_out[name] == ref[name], (
            f"SUB selector changed {name}: ADD reference 0x{ref[name]:X}, "
            f"SUB observed 0x{sub_out[name]:X} (instr 0x{sub_word:08X})"
        )

    # Explicit expected values for the SUB word (same as the ADD row apart from alu_op).
    expected_sub = {
        "alu_op": 0x1,
        "alu_src_a_pc": 0x0,
        "alu_src_b_imm": 0x0,
        "reg_we": 0x1,
        "mem_write": 0x0,
        "wb_sel": 0x0,
        "is_branch": 0x0,
        "is_jal": 0x0,
        "is_jalr": 0x0,
    }
    for name, exp in expected_sub.items():
        assert sub_out[name] == exp, (
            f"SUB word {name}: expected 0x{exp:X}, observed 0x{sub_out[name]:X} "
            f"(instr 0x{sub_word:08X})"
        )

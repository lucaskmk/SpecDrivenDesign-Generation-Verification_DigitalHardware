import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


# Expected outputs for the OP-class register-register ADD row of the
# control_unit contract (ALU=ADD, A_PC=0, B_IMM=0, WE=1, MW=0, WB=00,
# BR=0, JAL=0, JALR=0).
ADD_ROW_EXPECTED = {
    "alu_op": 0x0,        # ADD code 0000
    "alu_src_a_pc": 0x0,  # operand A from rs1
    "alu_src_b_imm": 0x0, # operand B from rs2
    "reg_we": 0x1,        # register write enabled
    "mem_write": 0x0,     # not a store
    "wb_sel": 0x0,        # ALU result code 00
    "is_branch": 0x0,
    "is_jal": 0x0,
    "is_jalr": 0x0,
}


def _sample_outputs(dut):
    """Read all nine public output ports of control_unit as integers."""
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
async def test_control_unit_reg_reg_add_selects_rs2_operand(dut):
    """Legal OP-class ADD (funct3 000, funct7 0000000) with distinct non-zero
    rd/rs1/rs2 drives ALU ADD, operand B from rs2, register write enabled,
    and ALU writeback, with no branch or jump flags. Combinational only:
    no clock is driven and no reset is applied."""

    # Legal source-level program: add x1, x2, x3 (rd=1, rs1=2, rs2=3).
    program = assemble_rv32i("add x1, x2, x3")
    add_word = program[0]

    # Drive the only input port and let the combinational outputs settle.
    dut.instr.value = add_word
    await Timer(1, unit="ns")

    observed = _sample_outputs(dut)

    # Compare all nine outputs against the ADD oracle row.
    for name, expected in ADD_ROW_EXPECTED.items():
        got = observed[name]
        assert got == expected, (
            f"{name} expected 0x{expected:X} for add x1,x2,x3 "
            f"(word 0x{add_word:08X}), observed 0x{got:X}"
        )

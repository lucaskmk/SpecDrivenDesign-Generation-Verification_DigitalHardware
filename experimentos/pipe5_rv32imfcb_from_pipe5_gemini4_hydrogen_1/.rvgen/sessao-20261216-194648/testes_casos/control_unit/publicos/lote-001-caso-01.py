import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


_VECTOR_WIDTHS = {
    "alu_op": 6,
    "alu_src_b": 2,
    "wb_sel": 2,
    "data_width": 2,
    "branch_op": 3,
    "fpu_unit_sel": 2,
    "fpu_op": 4,
    "csr_op": 3,
}


def _default_outputs():
    return {
        "alu_op": 0x00,
        "alu_src_a": 0,
        "alu_src_b": 0x0,
        "reg_write": 0,
        "wb_sel": 0x0,
        "data_write": 0,
        "data_width": 0x0,
        "load_unsigned": 0,
        "branch_op": 0x0,
        "is_branch": 0,
        "is_jal": 0,
        "is_jalr": 0,
        "fp_reg_write": 0,
        "is_fp": 0,
        "fpu_unit_sel": 0x0,
        "fpu_op": 0x0,
        "fp_uses_rm": 0,
        "fp_sets_flags": 0,
        "uses_rs1": 0,
        "uses_rs2": 0,
        "uses_fs1": 0,
        "uses_fs2": 0,
        "uses_fs3": 0,
        "is_csr": 0,
        "csr_op": 0x0,
        "is_ecall": 0,
        "is_ebreak": 0,
        "is_mret": 0,
        "is_illegal": 0,
    }


def _expected_with(**overrides):
    expected = _default_outputs()
    expected.update(overrides)
    return expected


def _format_port_value(port_name, value):
    if port_name in _VECTOR_WIDTHS:
        hex_digits = (_VECTOR_WIDTHS[port_name] + 3) // 4
        return f"0x{value:0{hex_digits}X}"
    return f"{value}"


@cocotb.test()
async def test_control_unit_control_transfer_decoding(dut):
    """Verify combinational decoding of JAL, JALR, and all six RV32I branches across all 29 output ports."""
    program = assemble_rv32imfcb_zicond_zicsr(
        "lbl_br:\n"
        "    jal x1, lbl_jal\n"
        "    jalr x6, x7, 12\n"
        "    beq x2, x3, lbl_br\n"
        "    bne x4, x5, lbl_br\n"
        "    blt x6, x7, lbl_br\n"
        "    bge x8, x9, lbl_br\n"
        "    bltu x10, x11, lbl_br\n"
        "lbl_jal:\n"
        "    bgeu x12, x13, lbl_br\n"
    )

    test_cases = [
        (0x00000000, "JAL", _expected_with(is_jal=1, reg_write=1, wb_sel=0x2)),
        (0x00000004, "JALR", _expected_with(is_jalr=1, reg_write=1, alu_src_b=0x1, wb_sel=0x2, uses_rs1=1)),
        (0x00000008, "BEQ", _expected_with(is_branch=1, branch_op=0x0, uses_rs1=1, uses_rs2=1)),
        (0x0000000C, "BNE", _expected_with(is_branch=1, branch_op=0x1, uses_rs1=1, uses_rs2=1)),
        (0x00000010, "BLT", _expected_with(is_branch=1, branch_op=0x4, uses_rs1=1, uses_rs2=1)),
        (0x00000014, "BGE", _expected_with(is_branch=1, branch_op=0x5, uses_rs1=1, uses_rs2=1)),
        (0x00000018, "BLTU", _expected_with(is_branch=1, branch_op=0x6, uses_rs1=1, uses_rs2=1)),
        (0x0000001C, "BGEU", _expected_with(is_branch=1, branch_op=0x7, uses_rs1=1, uses_rs2=1)),
    ]

    for pc, mnemonic, expected in test_cases:
        instr_word = program[pc]
        dut.instr.value = instr_word
        await Timer(1, unit="ns")

        for port_name, exp_val in expected.items():
            obs_val = int(getattr(dut, port_name).value)
            assert obs_val == exp_val, (
                f"{mnemonic} at PC 0x{pc:08X} (instr=0x{instr_word:08X}): "
                f"{port_name} expected {_format_port_value(port_name, exp_val)}, "
                f"got {_format_port_value(port_name, obs_val)}"
            )

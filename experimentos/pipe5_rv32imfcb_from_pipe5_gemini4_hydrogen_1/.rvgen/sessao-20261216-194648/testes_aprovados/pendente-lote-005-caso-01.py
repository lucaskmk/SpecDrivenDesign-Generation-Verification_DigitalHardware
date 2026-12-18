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

_ALL_OUTPUT_PORTS = (
    "alu_op",
    "alu_src_a",
    "alu_src_b",
    "reg_write",
    "wb_sel",
    "data_write",
    "data_width",
    "load_unsigned",
    "branch_op",
    "is_branch",
    "is_jal",
    "is_jalr",
    "fp_reg_write",
    "is_fp",
    "fpu_unit_sel",
    "fpu_op",
    "fp_uses_rm",
    "fp_sets_flags",
    "uses_rs1",
    "uses_rs2",
    "uses_fs1",
    "uses_fs2",
    "uses_fs3",
    "is_csr",
    "csr_op",
    "is_ecall",
    "is_ebreak",
    "is_mret",
    "is_illegal",
)


def _expected_outputs(**overrides):
    expected = {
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
    expected.update(overrides)
    return expected


def _format_port_value(port_name, value):
    if port_name in _VECTOR_WIDTHS:
        hex_digits = (_VECTOR_WIDTHS[port_name] + 3) // 4
        return f"0x{value:0{hex_digits}X}"
    return str(value)


def _assert_all_outputs(dut, mnemonic, expected):
    for port_name in _ALL_OUTPUT_PORTS:
        observed = int(getattr(dut, port_name).value)
        exp_val = expected[port_name]
        assert observed == exp_val, (
            f"{mnemonic}: port '{port_name}' expected "
            f"{_format_port_value(port_name, exp_val)}, got "
            f"{_format_port_value(port_name, observed)}"
        )


@cocotb.test()
async def test_control_unit_system_decode(dut):
    """Combinational decoding of all nine legal SYSTEM instructions."""
    program = assemble_rv32imfcb_zicond_zicsr(
        "csrrw x5, mscratch, x6\n"
        "csrrs x7, mscratch, x8\n"
        "csrrc x9, mscratch, x10\n"
        "csrrwi x11, mscratch, 5\n"
        "csrrsi x12, mscratch, 3\n"
        "csrrci x13, mscratch, 7\n"
        "ecall\n"
        "ebreak\n"
        "mret"
    )

    instructions = []
    pc = 0
    while pc in program:
        low = program[pc] & 0xFFFF
        if (low & 0x3) != 0x3:
            instructions.append(low)
            pc += 2
        else:
            high = program[pc + 2] & 0xFFFF
            instructions.append(((high << 16) | low) & 0xFFFFFFFF)
            pc += 4

    expected_cases = [
        ("CSRRW", _expected_outputs(reg_write=1, wb_sel=0x3, uses_rs1=1, is_csr=1, csr_op=0x1)),
        ("CSRRS", _expected_outputs(reg_write=1, wb_sel=0x3, uses_rs1=1, is_csr=1, csr_op=0x2)),
        ("CSRRC", _expected_outputs(reg_write=1, wb_sel=0x3, uses_rs1=1, is_csr=1, csr_op=0x3)),
        ("CSRRWI", _expected_outputs(reg_write=1, wb_sel=0x3, uses_rs1=0, is_csr=1, csr_op=0x5)),
        ("CSRRSI", _expected_outputs(reg_write=1, wb_sel=0x3, uses_rs1=0, is_csr=1, csr_op=0x6)),
        ("CSRRCI", _expected_outputs(reg_write=1, wb_sel=0x3, uses_rs1=0, is_csr=1, csr_op=0x7)),
        ("ECALL", _expected_outputs(is_ecall=1)),
        ("EBREAK", _expected_outputs(is_ebreak=1)),
        ("MRET", _expected_outputs(is_mret=1)),
    ]

    assert len(instructions) == len(expected_cases), (
        f"Expected {len(expected_cases)} assembled instructions, got {len(instructions)}"
    )

    for instr, (mnemonic, expected) in zip(instructions, expected_cases):
        dut.instr.value = instr & 0xFFFFFFFF
        await Timer(1, unit="ns")
        _assert_all_outputs(dut, mnemonic, expected)

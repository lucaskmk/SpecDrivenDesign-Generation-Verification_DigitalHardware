import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


def _assert_op_imm_outputs(dut, label, expected_alu_op):
    """Assert exact combinational values on all 12 control_unit output ports."""
    expected_vectors = (
        ("alu_op", dut.alu_op, expected_alu_op, 2),
        ("alu_src_b", dut.alu_src_b, 0x1, 1),
        ("wb_sel", dut.wb_sel, 0x0, 1),
        ("data_width", dut.data_width, 0x0, 1),
        ("branch_op", dut.branch_op, 0x0, 1),
    )
    for name, sig, expected, width_hex in expected_vectors:
        observed = int(sig.value)
        assert observed == expected, (
            f"{label}: expected {name}=0x{expected:0{width_hex}X}, "
            f"got 0x{observed:0{width_hex}X}"
        )

    expected_scalars = (
        ("alu_src_a", dut.alu_src_a, 0),
        ("reg_write", dut.reg_write, 1),
        ("data_write", dut.data_write, 0),
        ("load_unsigned", dut.load_unsigned, 0),
        ("is_branch", dut.is_branch, 0),
        ("is_jal", dut.is_jal, 0),
        ("is_jalr", dut.is_jalr, 0),
    )
    for name, sig, expected in expected_scalars:
        observed = int(sig.value)
        assert observed == expected, (
            f"{label}: expected {name}={expected}, got {observed}"
        )


@cocotb.test()
async def test_control_unit_op_imm_decoding(dut):
    """Verify combinational decoding of all 21 RV32I, Zbb, and Zbs OP-IMM instructions."""
    program = assemble_rv32imb_zicond(
        "addi x5, x10, 0\n"
        "addi x5, x10, 1688\n"
        "slti x6, x11, -1\n"
        "slti x6, x11, 1536\n"
        "sltiu x7, x12, 647\n"
        "xori x8, x13, 1152\n"
        "ori x9, x14, 1664\n"
        "andi x15, x16, 1024\n"
        "andi x15, x16, -1\n"
        "slli x5, x10, 0\n"
        "slli x5, x10, 31\n"
        "srli x6, x11, 0\n"
        "srli x6, x11, 31\n"
        "srai x7, x12, 0\n"
        "srai x7, x12, 31\n"
        "rori x8, x13, 0\n"
        "rori x8, x13, 31\n"
        "bclri x9, x14, 0\n"
        "bclri x9, x14, 31\n"
        "bexti x15, x16, 0\n"
        "bexti x15, x16, 31\n"
        "binvi x17, x18, 0\n"
        "binvi x17, x18, 31\n"
        "bseti x19, x20, 0\n"
        "bseti x19, x20, 31\n"
        "clz x21, x22\n"
        "ctz x23, x24\n"
        "cpop x25, x26\n"
        "sext.b x27, x28\n"
        "sext.h x29, x30\n"
        "orc.b x31, x1\n"
        "rev8 x2, x3"
    )

    expectations = (
        ("addi x5, x10, 0", 0x00),
        ("addi x5, x10, 1688", 0x00),
        ("slti x6, x11, -1", 0x03),
        ("slti x6, x11, 1536", 0x03),
        ("sltiu x7, x12, 647", 0x04),
        ("xori x8, x13, 1152", 0x05),
        ("ori x9, x14, 1664", 0x08),
        ("andi x15, x16, 1024", 0x09),
        ("andi x15, x16, -1", 0x09),
        ("slli x5, x10, 0", 0x02),
        ("slli x5, x10, 31", 0x02),
        ("srli x6, x11, 0", 0x06),
        ("srli x6, x11, 31", 0x06),
        ("srai x7, x12, 0", 0x07),
        ("srai x7, x12, 31", 0x07),
        ("rori x8, x13, 0", 0x1F),
        ("rori x8, x13, 31", 0x1F),
        ("bclri x9, x14, 0", 0x27),
        ("bclri x9, x14, 31", 0x27),
        ("bexti x15, x16, 0", 0x28),
        ("bexti x15, x16, 31", 0x28),
        ("binvi x17, x18, 0", 0x29),
        ("binvi x17, x18, 31", 0x29),
        ("bseti x19, x20, 0", 0x2A),
        ("bseti x19, x20, 31", 0x2A),
        ("clz x21, x22", 0x20),
        ("ctz x23, x24", 0x21),
        ("cpop x25, x26", 0x22),
        ("sext.b x27, x28", 0x23),
        ("sext.h x29, x30", 0x24),
        ("orc.b x31, x1", 0x25),
        ("rev8 x2, x3", 0x26),
    )

    assert len(program) == len(expectations), (
        f"Expected {len(expectations)} assembled instructions, got {len(program)}"
    )

    for index, (label, expected_alu_op) in enumerate(expectations):
        pc = index * 4
        assert pc in program, f"Missing instruction at PC 0x{pc:08X} ({label})"
        dut.instr.value = program[pc]
        await Timer(1, unit="ns")
        _assert_op_imm_outputs(dut, label, expected_alu_op)

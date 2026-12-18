import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_control_unit_op_class_non_alu_controls(dut):
    """Canonical OP word (xor, funct7 base, rd non-zero) routes rs1/rs2 to the
    ALU, writes rd from the ALU result and has no memory or jump activity."""
    # Legal source for one canonical OP-class instruction with non-zero rd.
    program = assemble_rv32i("xor x5, x6, x7")
    word = program[0]

    dut.instr.value = word
    await Timer(1, unit="ns")

    expected = {
        "reg_write": 1,
        "mem_write": 0,
        "mem_read": 0,
        "alu_src_a_pc": 0,
        "alu_src_b_imm": 0,
        "result_sel": 0x0,
        "is_jal": 0,
        "is_jalr": 0,
        "is_branch": 0,
        "data_width": 0x0,
    }

    for name, exp in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == exp, (
            f"{name} for OP-class word 0x{word:08X} (xor x5, x6, x7): "
            f"expected 0x{exp:X}, observed 0x{observed:X}"
        )

import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_control_unit_lw_load_decode(dut):
    """LW with non-zero rd/rs1 asserts mem_read and selects load data for write-back."""
    # Assemble one canonical load-word instruction from legal source.
    program = assemble_rv32i("lw x5, 8(x10)")
    assert len(program) == 1, (
        f"expected exactly one assembled instruction, observed {len(program)}"
    )
    word = program[0]

    # Drive the single word and let the combinational logic settle.
    dut.instr.value = word
    await Timer(1, unit="ns")

    expected = {
        "mem_read": 1,
        "result_sel": 0x1,
        "reg_write": 1,
        "mem_write": 0,
        "alu_src_a_pc": 0,
        "alu_src_b_imm": 1,
        "alu_op": 0x0,
        "is_jal": 0,
        "is_jalr": 0,
        "is_branch": 0,
        "data_width": 0x2,
    }

    for name, exp in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == exp, (
            f"{name} for LW word 0x{word:08X}: expected 0x{exp:X}, "
            f"observed 0x{observed:X}"
        )

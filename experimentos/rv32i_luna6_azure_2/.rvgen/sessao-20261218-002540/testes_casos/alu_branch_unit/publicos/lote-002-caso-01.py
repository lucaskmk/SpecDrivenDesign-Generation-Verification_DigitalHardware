import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_op_add_ignores_imm_i(dut):
    program = assemble_rv32i("add x3, x1, x2")
    instruction = program[0]

    dut.instr.value = instruction
    dut.rs1_data.value = 0x00000005
    dut.rs2_data.value = 0x00000007
    dut.imm_i.value = 0x00000000

    await Timer(1, unit="ns")

    expected = 0x0000000C
    observed = int(dut.alu_result.value)
    assert observed == expected, (
        f"Expected alu_result 0x{expected:08X} with imm_i 0x00000000, "
        f"observed 0x{observed:08X}"
    )

    dut.imm_i.value = 0xFFFFFFFF
    await Timer(1, unit="ns")

    observed = int(dut.alu_result.value)
    assert observed == expected, (
        f"Expected alu_result 0x{expected:08X} with imm_i 0xFFFFFFFF, "
        f"observed 0x{observed:08X}"
    )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sub_uses_funct7_selection(dut):
    program = assemble_rv32i("sub x3, x1, x2")

    dut.instr.value = program[0]
    dut.rs1_data.value = 0x12345678
    dut.rs2_data.value = 0x01020304
    dut.imm_i.value = 0x00000000

    await Timer(1, unit="ns")

    expected = 0x11325374
    observed = int(dut.alu_result.value)
    assert observed == expected, (
        f"Expected alu_result 0x{expected:08X}, observed 0x{observed:08X}"
    )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_add_wraparound(dut):
    program = assemble_rv32i("add x3, x1, x2")

    dut.instr.value = program[0]
    dut.rs1_data.value = 0xFFFFFFFF
    dut.rs2_data.value = 0x00000001
    dut.imm_i.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.alu_result.value)
    assert observed == 0x00000000, (
        "Expected wrapped ADD result 0x00000000, "
        f"observed 0x{observed:08X}"
    )

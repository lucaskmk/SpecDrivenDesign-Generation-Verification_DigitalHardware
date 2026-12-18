import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_register_or(dut):
    instruction = assemble_rv32imb_zicond("or x3, x1, x2")[0]
    a = 0xA5A50F0F
    b = 0x3C3C3333

    dut.instr.value = instruction
    dut.rs1_data.value = a
    dut.rs2_data.value = b
    await Timer(1, unit="ns")

    expected = a | b
    observed = int(dut.result.value)
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

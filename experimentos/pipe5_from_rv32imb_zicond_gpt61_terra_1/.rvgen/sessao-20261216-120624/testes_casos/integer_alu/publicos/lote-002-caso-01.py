import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_sub_distinct_positive_operands(dut):
    instruction = assemble_rv32imb_zicond("sub x3, x1, x2")[0]
    a = 0x00000007
    b = 0x00000005
    expected = (a - b) & 0xFFFFFFFF

    dut.instr.value = instruction
    dut.rs1_data.value = a
    dut.rs2_data.value = b
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

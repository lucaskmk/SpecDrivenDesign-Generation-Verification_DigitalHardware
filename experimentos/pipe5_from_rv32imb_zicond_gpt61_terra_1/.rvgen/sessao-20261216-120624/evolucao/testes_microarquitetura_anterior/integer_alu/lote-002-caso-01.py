import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_add_responds_to_rs1_change(dut):
    instruction = assemble_rv32imb_zicond("add x3, x1, x2")[0]
    first_operand = 0x00000007
    second_operand = 0x00000005

    dut.instr.value = instruction
    dut.rs1_data.value = first_operand
    dut.rs2_data.value = second_operand
    await Timer(1, unit="ns")

    expected = (first_operand + second_operand) & 0xFFFFFFFF
    observed = int(dut.result.value)
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

    first_operand = 0x00000011
    dut.rs1_data.value = first_operand
    await Timer(1, unit="ns")

    expected = (first_operand + second_operand) & 0xFFFFFFFF
    observed = int(dut.result.value)
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_invalid_lui_outputs_zero(dut):
    instruction = assemble_rv32imb_zicond("lui x0, 0")[0]

    dut.valid.value = 0
    dut.instr.value = instruction
    dut.pc.value = 0x00000100
    dut.immediate.value = 0x12345000
    dut.operand1.value = 0x11111111
    dut.operand2.value = 0x22222222

    await Timer(1, unit="ns")

    result = int(dut.result.value)
    redirect = int(dut.redirect.value)
    target = int(dut.redirect_target.value)

    assert result == 0x00000000, (
        f"Expected result 0x00000000, observed 0x{result:08X}"
    )
    assert redirect == 0, f"Expected redirect 0, observed {redirect}"
    assert target == 0x00000000, (
        f"Expected redirect target 0x00000000, observed 0x{target:08X}"
    )

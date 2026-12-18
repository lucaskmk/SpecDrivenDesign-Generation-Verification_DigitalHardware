import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_auipc_pc_relative_result(dut):
    pc = 0x00001000
    immediate = 0x12345000
    instruction = assemble_rv32imb_zicond("auipc x5, 0x12345")[0]

    dut.valid.value = 1
    dut.instr.value = instruction
    dut.pc.value = pc
    dut.immediate.value = immediate
    dut.operand1.value = 0x11111111
    dut.operand2.value = 0x22222222

    await Timer(1, unit="ns")

    expected = (pc + immediate) & 0xFFFFFFFF
    observed = int(dut.result.value)
    assert observed == expected, (
        f"Expected result 0x{expected:08X}, observed 0x{observed:08X}"
    )

    redirect = int(dut.redirect.value)
    assert redirect == 0, f"Expected redirect 0, observed {redirect}"

    target = int(dut.redirect_target.value)
    assert target == 0x00000000, (
        f"Expected redirect_target 0x00000000, observed 0x{target:08X}"
    )

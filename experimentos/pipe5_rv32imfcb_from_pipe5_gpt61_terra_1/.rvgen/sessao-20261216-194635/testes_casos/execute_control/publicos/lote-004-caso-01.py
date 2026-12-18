import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_auipc_adds_pc_and_immediate(dut):
    instruction = assemble_rv32imfcb_zicond_zicsr(
        "auipc x5, 0x12345"
    )[0]
    pc = 0x00001000
    immediate = 0x12345000

    dut.valid.value = 1
    dut.instr.value = instruction
    dut.pc.value = pc
    dut.sequential_pc.value = 0x00001004
    dut.immediate.value = immediate
    dut.operand1.value = 0x00000000
    dut.operand2.value = 0x00000000

    await Timer(1, unit="ns")

    expected = (pc + immediate) & 0xFFFFFFFF
    result = int(dut.result.value)
    redirect = int(dut.redirect.value)
    target = int(dut.redirect_target.value)

    assert result == expected, (
        f"Expected result 0x{expected:08X}, observed 0x{result:08X}"
    )
    assert redirect == 0, f"Expected redirect 0, observed {redirect}"
    assert target == 0x00000000, (
        f"Expected redirect_target 0x00000000, observed 0x{target:08X}"
    )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_add_defaults_to_zero(dut):
    program = assemble_rv32imfcb_zicond_zicsr("add x3, x4, x5")
    if isinstance(program, (bytes, bytearray)):
        instruction = int.from_bytes(program[:4], byteorder="little")
    else:
        instruction = program[0]

    dut.valid.value = 1
    dut.instr.value = instruction
    dut.pc.value = 0x00000000
    dut.sequential_pc.value = 0x00000004
    dut.immediate.value = 0x12345000
    dut.operand1.value = 0x00000000
    dut.operand2.value = 0x00000000

    await Timer(1, unit="ns")

    result = int(dut.result.value)
    redirect = int(dut.redirect.value)
    target = int(dut.redirect_target.value)

    assert result == 0x00000000, (
        f"Expected result 0x00000000, observed 0x{result:08X}"
    )
    assert redirect == 0, f"Expected redirect 0, observed {redirect}"
    assert target == 0x00000000, (
        f"Expected redirect_target 0x00000000, observed 0x{target:08X}"
    )

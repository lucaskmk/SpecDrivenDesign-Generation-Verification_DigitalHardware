import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_lui_valid_qualification(dut):
    assembled = assemble_rv32imfcb_zicond_zicsr("lui x5, 0x12345")
    if isinstance(assembled, (bytes, bytearray)):
        instruction = int.from_bytes(assembled[:4], "little")
    else:
        instruction = assembled[0]

    dut.valid.value = 1
    dut.instr.value = instruction
    dut.pc.value = 0x00000100
    dut.sequential_pc.value = 0x00000104
    dut.immediate.value = 0x12345000
    dut.operand1.value = 0x87654321
    dut.operand2.value = 0xABCDEF01

    async def check_outputs(expected_result, expected_redirect, expected_target):
        await Timer(1, unit="ns")
        result = int(dut.result.value)
        redirect = int(dut.redirect.value)
        target = int(dut.redirect_target.value)
        assert result == expected_result, (
            f"Expected result 0x{expected_result:08X}, observed 0x{result:08X}"
        )
        assert redirect == expected_redirect, (
            f"Expected redirect {expected_redirect}, observed {redirect}"
        )
        assert target == expected_target, (
            f"Expected redirect_target 0x{expected_target:08X}, "
            f"observed 0x{target:08X}"
        )

    await check_outputs(0x12345000, 0, 0x00000000)

    dut.valid.value = 0
    await check_outputs(0x00000000, 0, 0x00000000)

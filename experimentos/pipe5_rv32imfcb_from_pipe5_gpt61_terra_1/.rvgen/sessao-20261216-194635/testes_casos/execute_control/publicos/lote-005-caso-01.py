import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def single_instruction(source):
    assembled = assemble_rv32imfcb_zicond_zicsr(source)
    if isinstance(assembled, int):
        return assembled
    if isinstance(assembled, (bytes, bytearray)):
        assert len(assembled) == 4
        return int.from_bytes(assembled, byteorder="little")
    if len(assembled) == 1:
        return int(assembled[0])
    assert len(assembled) == 4 and all(0 <= byte <= 0xFF for byte in assembled)
    return int.from_bytes(bytes(assembled), byteorder="little")


@cocotb.test()
async def test_integer_load_forwarded_base(dut):
    instruction = single_instruction("lw x5, 37(x6)")
    immediate = 0x00000025

    dut.valid.value = 1
    dut.instr.value = instruction
    dut.pc.value = 0x00001000
    dut.sequential_pc.value = 0x00001004
    dut.immediate.value = immediate
    dut.operand2.value = 0xA5A5A5A5

    for base in (0x00000100, 0x12345678, 0xFFFFFFF0):
        dut.operand1.value = base
        await Timer(1, unit="ns")

        expected = (base + immediate) & 0xFFFFFFFF
        result = int(dut.result.value)
        redirect = int(dut.redirect.value)
        target = int(dut.redirect_target.value)

        assert result == expected, (
            f"Base 0x{base:08X}: expected result 0x{expected:08X}, "
            f"observed 0x{result:08X}"
        )
        assert redirect == 0, (
            f"Base 0x{base:08X}: expected redirect 0, observed {redirect}"
        )
        assert target == 0x00000000, (
            f"Base 0x{base:08X}: expected target 0x00000000, "
            f"observed 0x{target:08X}"
        )

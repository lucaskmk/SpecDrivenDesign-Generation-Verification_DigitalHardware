import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def first_instruction_word(assembled):
    """Return the first assembled instruction as an integer."""
    if isinstance(assembled, int):
        return assembled

    if isinstance(assembled, (bytes, bytearray)):
        return int.from_bytes(assembled[:2], byteorder="little")

    if isinstance(assembled, str):
        return int(assembled, 0)

    first = assembled[0]
    if isinstance(first, (bytes, bytearray)):
        return int.from_bytes(first[:2], byteorder="little")
    if isinstance(first, str):
        return int(first, 0)
    return int(first)


@cocotb.test()
async def test_negative_c_addi_sign_extension(dut):
    source = "c.addi x0, -1"
    compressed = first_instruction_word(
        assemble_rv32imfcb_zicond_zicsr(source)
    ) & 0xFFFF

    dut.instr_data.value = (0xA5C3 << 16) | compressed
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_canonical.value),
        int(dut.instr_raw.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (0xFFF00013, compressed, 1, 0)
    assert observed == expected, f"expected {expected}, observed {observed}"

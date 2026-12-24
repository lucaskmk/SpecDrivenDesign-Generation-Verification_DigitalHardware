import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


# Two 16-bit instructions fill exactly one 32-bit fetch word: the first is the
# instruction under test, the second is the following legal code.
SOURCE = """
    c.addi x13, -3
    c.li x11, 5
"""


def first_fetch_word(program):
    """Return the 32-bit little-endian fetch word at address 0.

    Accepts a byte image, a sequence of integers, or an address-to-integer map.
    Integers may be packed 32-bit words or individual 16-bit instructions.
    """
    if isinstance(program, (bytes, bytearray)):
        return int.from_bytes(program[:4], "little")
    if isinstance(program, dict):
        units = [int(program[address]) for address in sorted(program)]
    else:
        units = [int(unit) for unit in program]
    if len(units) >= 2 and units[0] <= 0xFFFF:
        return ((units[1] & 0xFFFF) << 16) | units[0]
    return units[0]


@cocotb.test()
async def compressed_raw_instr_is_zero_extended(dut):
    """raw_instr is the original C.ADDI halfword, zero-extended to 32 bits."""
    fetch_word = first_fetch_word(assemble_rv32imfcb_zicond_zicsr(SOURCE))
    original = fetch_word & 0xFFFF
    following = fetch_word >> 16

    # Stimulus sanity: a 16-bit instruction followed by nonzero later code.
    assert original & 0x3 != 0x3, (
        f"stimulus: expected a 16-bit encoding, assembled 0x{original:04X}"
    )
    assert following != 0x0000, (
        f"stimulus: expected a nonzero upper half, "
        f"assembled 0x{fetch_word:08X}"
    )

    dut.instr_in.value = fetch_word
    await Timer(1, unit="ns")

    # Support: the input was treated as a legal compressed instruction.
    is_compressed = int(dut.is_compressed.value)
    assert is_compressed == 1, (
        f"is_compressed for instr_in=0x{fetch_word:08X}: "
        f"expected 1, observed {is_compressed}"
    )
    illegal_c = int(dut.illegal_c.value)
    assert illegal_c == 0, (
        f"illegal_c for instr_in=0x{fetch_word:08X}: "
        f"expected 0, observed {illegal_c}"
    )

    # Focal behavior: original halfword below, all zeros above.
    raw_instr = int(dut.raw_instr.value)
    assert raw_instr == original, (
        f"raw_instr for instr_in=0x{fetch_word:08X}: "
        f"expected 0x{original:08X}, observed 0x{raw_instr:08X}"
    )

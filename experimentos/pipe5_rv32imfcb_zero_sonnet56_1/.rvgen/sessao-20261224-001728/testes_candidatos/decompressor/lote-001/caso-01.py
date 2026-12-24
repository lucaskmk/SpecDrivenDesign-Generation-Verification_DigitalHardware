import cocotb
from cocotb.triggers import Timer


def encode_addi(rd, rs1, imm):
    """Encode RV32I ADDI (I-type: imm[11:0] | rs1 | 0x0 | rd | 0x13)."""
    return (
        ((imm & 0xFFF) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((rd & 0x1F) << 7)
        | 0x13
    ) & 0xFFFFFFFF


@cocotb.test()
async def pass_through_32_bit_instruction(dut):
    """A 32-bit instruction passes through, neither compressed nor illegal."""
    source = "addi x5, x6, -1365"
    words = [encode_addi(rd=5, rs1=6, imm=-1365)]
    assert len(words) == 1, (
        f"'{source}': expected 1 assembled word, observed {len(words)}"
    )
    raw = int(words[0])

    # Stimulus preconditions: 32-bit length class with a nonzero upper half.
    assert raw & 0x3 == 0x3, (
        f"'{source}': expected a 32-bit encoding, observed 0x{raw:08X}"
    )
    assert raw >> 16 != 0, (
        f"'{source}': expected a nonzero upper half, observed 0x{raw:08X}"
    )

    dut.raw.value = raw
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_out.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (raw, 0, 0)

    assert observed == expected, (
        f"raw=0x{raw:08X}: expected (instr_out, is_compressed, illegal) = "
        f"(0x{expected[0]:08X}, {expected[1]}, {expected[2]}), observed "
        f"(0x{observed[0]:08X}, {observed[1]}, {observed[2]})"
    )

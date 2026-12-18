import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_expand_compressed_reg_field_lowest_maps_to_x8(dut):
    # Focal behavior: a compressed register field is emitted as the 5-bit
    # register number obtained by prefixing "01" to the field, so the lowest
    # field value denotes x8 (01000) and never x0 (00000).
    #
    # Stimulus: C.ADDI x8, 0 -- the same quadrant-1 / funct3=000 group as the
    # already-witnessed compressed NOP (C.NOP = addi x0, x0, 0), with the
    # register field driven to the value denoting x8 and the immediate held
    # at zero. The upper fetch half is driven non-zero so the word is not
    # all zeros.
    #
    # Encoding of C.ADDI x8, 0 (ci = instr_fetch[15:0]):
    #   ci(15:13) = 000    (funct3)
    #   ci(12)    = 0      (imm[5])
    #   ci(11:7)  = 01000  (rd = x8)
    #   ci(6:2)   = 00000  (imm[4:0])
    #   ci(1:0)   = 01     (quadrant 1)
    #   => ci = 0x0401
    #
    # Canonical 32-bit expansion: addi x8, x8, 0
    #   imm[11:0] = 0x000, rs1 = 01000, funct3 = 000, rd = 01000,
    #   opcode = 0010011  => 0x00040413
    #
    # c_expand is purely combinational: no clock, no reset. Drive the single
    # input and sample the settled outputs.

    instr_fetch = 0xDEAD0401  # non-zero upper half; low half = C.ADDI x8, 0
    dut.instr_fetch.value = instr_fetch
    await Timer(1, unit="ns")

    observed_instr32 = int(dut.instr32.value)
    observed_is_compr = int(dut.is_compr.value)
    observed_illegal = int(dut.illegal.value)

    # Consistency with the 16-bit length-classification prerequisite:
    # instr_fetch(1:0) = 01 != 11, so the word is in the 16-bit fetch class.
    assert observed_is_compr == 1, (
        f"expected is_compr = 1 for a 16-bit fetch; observed {observed_is_compr}"
    )

    # Consistency with the legal-encoding prerequisite: C.ADDI with a
    # non-zero destination field is a legal encoding.
    assert observed_illegal == 0, (
        f"expected illegal = 0 for legal C.ADDI x8, 0; observed {observed_illegal}"
    )

    # Focal observation: the canonical 32-bit add-immediate expansion.
    expected_instr32 = 0x00040413  # addi x8, x8, 0
    assert observed_instr32 == expected_instr32, (
        f"expected instr32 = 0x{expected_instr32:08x} (addi x8, x8, 0); "
        f"observed 0x{observed_instr32:08x}"
    )

    # The decompression path was taken, not 32-bit pass-through: instr32
    # must differ from the raw fetch word.
    assert observed_instr32 != instr_fetch, (
        f"expected instr32 (0x{observed_instr32:08x}) to differ from the raw "
        f"fetch (0x{instr_fetch:08x})"
    )

    # Focal coverage: the emitted rd and rs1 fields are both x8 (01000),
    # i.e. non-zero. The lowest compressed field value never maps to x0.
    rd_field = (observed_instr32 >> 7) & 0x1F
    rs1_field = (observed_instr32 >> 15) & 0x1F

    assert rd_field == 0x08, (
        f"expected rd field = 0x08 (x8); observed 0x{rd_field:02x}"
    )
    assert rs1_field == 0x08, (
        f"expected rs1 field = 0x08 (x8); observed 0x{rs1_field:02x}"
    )
    assert rd_field != 0x00, (
        f"expected rd field to be non-zero (x8, never x0); "
        f"observed 0x{rd_field:02x}"
    )
    assert rs1_field != 0x00, (
        f"expected rs1 field to be non-zero (x8, never x0); "
        f"observed 0x{rs1_field:02x}"
    )

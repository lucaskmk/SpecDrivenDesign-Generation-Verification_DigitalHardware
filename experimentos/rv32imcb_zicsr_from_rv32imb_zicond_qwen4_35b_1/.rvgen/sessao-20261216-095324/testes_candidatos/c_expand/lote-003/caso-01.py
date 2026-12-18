import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_addi_negative_immediate_sign_extension(dut):
    # Focal causal behavior: a legal compressed add-immediate with a
    # negative immediate expands to the canonical 32-bit add-immediate
    # whose immediate field is sign-extended from the compressed sign bit.
    #
    # Stimulus: C.ADDI x10, -1 (ci = 0x157D), using the same destination
    # register (x10) as the existing zero-immediate witness.
    #   ci(12)   = 1       (compressed sign bit, negative)
    #   ci(6:2)  = 11111   (low 5 immediate source bits)
    #   ci(11:7) = 01010   (x10)
    # Expected canonical 32-bit form: addi x10, x10, -1 -> 0xFFF50513.
    #
    # c_expand is purely combinational (no clock, no reset). Drive the
    # single input port and sample the settled outputs after one delta.
    ci = 0x157D  # C.ADDI x10, -1 (16-bit compressed encoding)
    dut.instr_fetch.value = ci
    await Timer(1, unit="ns")

    is_compr = int(dut.is_compr.value)
    illegal = int(dut.illegal.value)
    instr32 = int(dut.instr32.value)

    # Support observation: 16-bit fetch class and legal compressed path.
    assert is_compr == 1, (
        f"expected is_compr = 1 for a 16-bit compressed encoding; "
        f"observed {is_compr}"
    )
    assert illegal == 0, (
        f"expected illegal = 0 for a legal C.ADDI encoding; "
        f"observed {illegal}"
    )

    # Focal observation: canonical 32-bit add-immediate with the
    # immediate field sign-extended from the compressed sign bit.
    expected_instr32 = 0xFFF50513  # addi x10, x10, -1
    assert instr32 == expected_instr32, (
        f"expected instr32 = 0x{expected_instr32:08x} "
        f"(addi x10, x10, -1); observed 0x{instr32:08x}"
    )

    # The upper immediate bits (instr32[31:26], i.e. imm[11:6]) must
    # replicate the compressed sign bit ci(12) = 1.
    upper_imm = (instr32 >> 26) & 0x3F
    assert upper_imm == 0x3F, (
        f"expected upper immediate bits (31:26) = 0x3F "
        f"(sign extension of ci(12)=1); observed 0x{upper_imm:02x}"
    )

    # The low immediate bits (instr32[25:20], i.e. imm[5:0]) must match
    # the compressed immediate source bits: bit 25 = ci(12) = 1 and
    # bits 24:20 = ci(6:2) = 11111.
    low_imm = (instr32 >> 20) & 0x3F
    assert low_imm == 0x3F, (
        f"expected low immediate bits (25:20) = 0x3F "
        f"(ci(12)=1, ci(6:2)=11111); observed 0x{low_imm:02x}"
    )

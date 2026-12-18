import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_b_one_position_shift(dut):
    """
    Focal behavior: B-type immediate production with one-position field shift.

    Stimulus: an instruction word whose bits 11:8 form a nonzero 4-bit field
    (0xF), bit 7 is set, and all other imm_b source bits (31, 30:25) are
    cleared.  This yields instr = 0x00000F80.

    Observations:
      - imm_b(4:1) carries instr(11:8) shifted one position left, so its
        numeric contribution to imm_b is 2 * value(instr(11:8)) = 0x1E.
      - imm_b(0) is the implicit LSB and must be zero.
      - imm_b is distinguishable from imm_i, imm_s, imm_u and imm_j on this
        vector (imm_i = imm_u = imm_j = 0x0, imm_s = 0x1F, imm_b = 0x81E).
    """
    # Drive the stimulus word.  Bits 11:8 = 0xF, bit 7 = 1, all other bits 0.
    dut.instr.value = 0x00000F80
    # Pure combinational block: outputs settle in the same delta cycle.
    await Timer(1, unit="ns")

    # Sample all five outputs in a single observation (simultaneity).
    imm_i_val = int(dut.imm_i.value)
    imm_s_val = int(dut.imm_s.value)
    imm_b_val = int(dut.imm_b.value)
    imm_u_val = int(dut.imm_u.value)
    imm_j_val = int(dut.imm_j.value)

    # --- Focal observation 1: one-position field shift -------------------
    # instr(11:8) = 0xF = 15.  Its contribution to imm_b must be 2*15 = 30
    # (0x1E), i.e. imm_b(4:1) = instr(11:8) placed at bit positions 4..1.
    field_11_8 = (0x00000F80 >> 8) & 0xF          # 0xF
    expected_shifted = field_11_8 << 1             # 0x1E
    observed_shifted = imm_b_val & 0x1E            # bits 4:1 of imm_b
    assert observed_shifted == expected_shifted, (
        f"imm_b(4:1) one-position shift: expected {expected_shifted:#010x}, "
        f"observed {observed_shifted:#010x}"
    )

    # --- Focal observation 2: implicit LSB is zero -----------------------
    assert (imm_b_val & 0x1) == 0, (
        f"imm_b(0) must be the implicit zero LSB, observed {imm_b_val & 1}"
    )

    # --- Focal observation 3: full imm_b value on this vector ------------
    # imm_b(11) = instr(7) = 1  -> 0x800
    # imm_b(4:1) = 0xF          -> 0x01E
    # imm_b(10:5) = 0, imm_b(12) = 0, sign fill = 0
    # Total: 0x0000081E
    expected_imm_b = 0x0000081E
    assert imm_b_val == expected_imm_b, (
        f"imm_b full value: expected {expected_imm_b:#010x}, "
        f"observed {imm_b_val:#010x}"
    )

    # --- Distinguishability: imm_b differs from every other form --------
    # On this vector: imm_i = 0x00000000, imm_s = 0x0000001F,
    #                 imm_u = 0x00000000, imm_j = 0x00000000.
    assert imm_b_val != imm_i_val, (
        f"imm_b must differ from imm_i: both are {imm_b_val:#010x}"
    )
    assert imm_b_val != imm_s_val, (
        f"imm_b must differ from imm_s: both are {imm_b_val:#010x}"
    )
    assert imm_b_val != imm_u_val, (
        f"imm_b must differ from imm_u: both are {imm_b_val:#010x}"
    )
    assert imm_b_val != imm_j_val, (
        f"imm_b must differ from imm_j: both are {imm_b_val:#010x}"
    )

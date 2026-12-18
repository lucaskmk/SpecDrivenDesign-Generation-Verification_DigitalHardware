import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_u_no_sign_extend(dut):
    """imm_u reproduces instr(31:12) bit-for-bit into imm_u(31:12) and forces
    imm_u(11:0) to constant zero, with no sign extension.  The all-ones vector
    is the canonical discriminator: the four sign-extended forms yield
    0xFFFFFFFF (imm_i, imm_s) or 0xFFFFFFFE (imm_b, imm_j), while imm_u must
    yield 0xFFFFF000 — proving that no sign-extension is applied and that the
    lower 12 bits are forced to zero."""

    # Drive the all-ones instruction word (every bit set).
    instr_val = 0xFFFFFFFF
    dut.instr.value = instr_val
    await Timer(1, unit="ns")

    # Sample all five outputs in one observation (purely combinational).
    imm_i_val = int(dut.imm_i.value)
    imm_s_val = int(dut.imm_s.value)
    imm_b_val = int(dut.imm_b.value)
    imm_u_val = int(dut.imm_u.value)
    imm_j_val = int(dut.imm_j.value)

    # Expected imm_u: upper 20 bits pass through unchanged, lower 12 bits forced to zero.
    # instr(31:12) = 0xFFFFF  →  imm_u(31:12) = 0xFFFFF, imm_u(11:0) = 0x000
    expected_imm_u = instr_val & 0xFFFFF000  # 0xFFFFF000

    # --- Primary assertion: imm_u value ---
    assert imm_u_val == expected_imm_u, (
        f"imm_u: expected {expected_imm_u:#010x}, observed {imm_u_val:#010x}"
    )

    # --- Discriminator assertions: imm_u must differ from each sign-extended form ---
    # imm_i and imm_s are sign-extended to 0xFFFFFFFF; imm_b and imm_j have
    # their LSB forced to zero, yielding 0xFFFFFFFE.  None equals 0xFFFFF000.
    assert imm_u_val != imm_i_val, (
        f"imm_u ({imm_u_val:#010x}) must differ from imm_i ({imm_i_val:#010x})"
    )
    assert imm_u_val != imm_s_val, (
        f"imm_u ({imm_u_val:#010x}) must differ from imm_s ({imm_s_val:#010x})"
    )
    assert imm_u_val != imm_b_val, (
        f"imm_u ({imm_u_val:#010x}) must differ from imm_b ({imm_b_val:#010x})"
    )
    assert imm_u_val != imm_j_val, (
        f"imm_u ({imm_u_val:#010x}) must differ from imm_j ({imm_j_val:#010x})"
    )

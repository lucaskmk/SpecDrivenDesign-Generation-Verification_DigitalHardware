import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_s_low_field_from_instr_11_7(dut):
    """Focal: imm_s(4:0) follows instr(11:7) with zero fill region above.

    Stimulus: addi x5, x0, 0 — a legal RV32I instruction whose bits[11:7]
    (the rd field = x5 = 0b00101) serve as the S-type low-field source,
    bits[31:25] are zero (high field cleared), and bit[31] is zero (sign
    cleared).  The S-type immediate therefore reduces to the numeric value
    of the low field (5) with a zero fill region: imm_s = 0x00000005.

    The instruction word below is the canonical RV32I encoding of
    `addi x5, x0, 0` (opcode 0x13, funct3 0x0, rd=5, rs1=0, imm=0):
    imm[31:20]=0x000, rs1=00000, funct3=000, rd=00101, opcode=0010011,
    which yields 0x00000293.  It is inlined here so the testbench has no
    external helper-module dependency on sys.path while preserving the
    exact same stimulus vector.
    """
    # --- Encode stimulus (canonical encoding of `addi x5, x0, 0`) ---
    instr_word = 0x00000293

    # Ensure the value fits in 32 bits (mask for safety)
    instr_word &= 0xFFFFFFFF

    # --- Drive input and allow combinational settling ---
    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    # --- Focal assertion: imm_s equals sign-extended S-type field ---
    # With instr[31:25] = 0x00 and instr[11:7] = 0x05, the 12-bit field
    # is 0b000000000101 = 5.  Sign bit instr[31] = 0, so the fill region
    # imm_s[31:12] is all zeros.  Result: 0x00000005.
    expected_imm_s = 0x00000005
    observed_imm_s = int(dut.imm_s.value)
    assert observed_imm_s == expected_imm_s, (
        f"imm_s: expected {expected_imm_s:#010x}, "
        f"observed {observed_imm_s:#010x}"
    )

    # --- Simultaneous observation of remaining outputs ---
    # Recorded (not asserted as new mappings) to confirm that imm_s is
    # distinguishable from the other four forms and that all outputs
    # settle together with no inter-output latency.
    observed_imm_i = int(dut.imm_i.value)
    observed_imm_b = int(dut.imm_b.value)
    observed_imm_u = int(dut.imm_u.value)
    observed_imm_j = int(dut.imm_j.value)

    # Distinguishability: imm_s must not coincide with any other form
    # on this vector, proving it is not a mis-route or shared wire.
    other_values = (observed_imm_i, observed_imm_b, observed_imm_u, observed_imm_j)
    assert observed_imm_s not in other_values, (
        f"imm_s ({observed_imm_s:#010x}) is indistinguishable from other "
        f"forms on this vector: imm_i={observed_imm_i:#010x}, "
        f"imm_b={observed_imm_b:#010x}, imm_u={observed_imm_u:#010x}, "
        f"imm_j={observed_imm_j:#010x}"
    )

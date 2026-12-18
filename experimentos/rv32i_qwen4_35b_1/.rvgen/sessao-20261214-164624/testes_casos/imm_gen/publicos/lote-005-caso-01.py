import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(rd, offset):
    """
    Assemble a legal RV32I JAL instruction from source-level fields.

    Parameters:
        rd:     destination register number (0-31)
        offset: jump offset in bytes; must be even and in [-1048576, +1048574]

    Returns:
        32-bit instruction word as a Python integer.

    J-type encoding (normative):
        instr(31)    = offset[20]       (sign / MSB of 21-bit source)
        instr(30:21) = offset[10:1]
        instr(20)    = offset[11]
        instr(19:12) = offset[19:12]
        instr(11:7)  = rd
        instr(6:0)   = 0x6F             (JAL opcode)
    """
    assert offset % 2 == 0, f"JAL offset must be even, got {offset}"
    assert -1048576 <= offset <= 1048574, f"JAL offset {offset} out of range"

    # Represent offset as a 21-bit two's-complement value.
    if offset < 0:
        src21 = (offset + (1 << 21)) & 0x1FFFFF
    else:
        src21 = offset & 0x1FFFFF

    bit31    = (src21 >> 20) & 1
    bits30_21 = (src21 >> 1) & 0x3FF   # source bits 10:1
    bit20    = (src21 >> 11) & 1
    bits19_12 = (src21 >> 12) & 0xFF   # source bits 19:12

    return (
        (bit31 << 31)
        | (bits30_21 << 21)
        | (bit20 << 20)
        | (bits19_12 << 12)
        | (rd << 7)
        | 0x6F
    )


def compute_imm_j_expected(instr):
    """
    Independently compute the expected imm_j from an instruction word,
    following the normative bit-map table for the J-type immediate.

    Source assembly (MSB -> LSB):
        instr(31) || instr(19:12) || instr(20) || instr(30:21) || '0'
    Width: 21 bits.  Sign-extended to 32 bits via two's complement.
    """
    bit31     = (instr >> 31) & 1
    bits19_12 = (instr >> 12) & 0xFF
    bit20     = (instr >> 20) & 1
    bits30_21 = (instr >> 21) & 0x3FF

    # Assemble the 21-bit source vector.
    source = (bit31 << 20) | (bits19_12 << 12) | (bit20 << 11) | (bits30_21 << 1)

    # Sign-extend from 21 bits to 32 bits.
    if source & (1 << 20):
        signed_value = source - (1 << 21)
    else:
        signed_value = source

    return signed_value & 0xFFFFFFFF


@cocotb.test()
async def test_imm_j_sign_extension(dut):
    """
    Focal behavior: C-J (operation O5) — J-type immediate derivation.

    Drives a single legal JAL instruction whose negative jump offset has
    magnitude outside the I-, S-, and B-type immediate ranges, then verifies
    that the public imm_j output equals the independently recomputed
    sign-extended 21-bit J source, bit-exactly on all 32 bits.

    The imm_gen entity is purely combinational: no clk, no rst, no enable.
    """
    # ------------------------------------------------------------------
    # Stimulus: assemble a legal JAL with rd=x1, offset=-8192.
    #
    # -8192 is negative, even, and has magnitude 8192 > 4096, so it lies
    # outside the representable range of I-type (-2048..+2047), S-type
    # (-2048..+2047), and B-type (-4096..+4094) immediates.
    #
    # The rd field (=1) is chosen so that the resulting instruction word
    # produces an imm_j value distinct from what the I, S, B, and U source
    # derivations would yield for the same word.
    # ------------------------------------------------------------------
    instr_word = assemble_rv32i(rd=1, offset=-8192)

    # Drive the sole input port.
    dut.instr.value = instr_word

    # Allow combinational settling (no clock edge required).
    await Timer(1, unit="ns")

    # ------------------------------------------------------------------
    # Expected value: independently recomputed from the normative bit map.
    # ------------------------------------------------------------------
    expected_imm_j = compute_imm_j_expected(instr_word)

    # ------------------------------------------------------------------
    # Observation: read the focal output and assert bit-exact match.
    # ------------------------------------------------------------------
    observed_imm_j = int(dut.imm_j.value)

    assert observed_imm_j == expected_imm_j, (
        f"imm_j mismatch for JAL rd=x1 offset=-8192: "
        f"expected 0x{expected_imm_j:08X}, observed 0x{observed_imm_j:08X}"
    )

    # ------------------------------------------------------------------
    # Diagnostic context: read the four non-focal outputs once.
    # These are NOT asserted and contribute no newly covered behavior.
    # ------------------------------------------------------------------
    _diag_i = int(dut.imm_i.value)
    _diag_s = int(dut.imm_s.value)
    _diag_b = int(dut.imm_b.value)
    _diag_u = int(dut.imm_u.value)

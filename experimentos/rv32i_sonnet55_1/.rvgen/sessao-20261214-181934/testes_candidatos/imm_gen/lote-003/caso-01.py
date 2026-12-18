import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def _bit(word, index):
    """Return bit `index` of `word` as 0 or 1."""
    return (word >> index) & 1


def _ref_s_format(word):
    """Build the S-format immediate per output bit from the spec table."""
    out = 0
    for i in range(0, 5):
        out |= _bit(word, 7 + i) << i           # imm[4:0]  <- instr[11:7]
    for i in range(5, 12):
        out |= _bit(word, 25 + (i - 5)) << i    # imm[11:5] <- instr[31:25]
    for i in range(12, 32):
        out |= _bit(word, 31) << i              # imm[31:12] <- sign
    return out


def _ref_i_format(word):
    """Build the I-format immediate per output bit (used only as a differing reference)."""
    out = 0
    for i in range(0, 12):
        out |= _bit(word, 20 + i) << i
    for i in range(12, 32):
        out |= _bit(word, 31) << i
    return out


def _ref_b_format(word):
    """Build the B-format immediate per output bit (used only as a differing reference)."""
    out = 0
    for i in range(1, 5):
        out |= _bit(word, 7 + i) << i           # imm[4:1]  <- instr[11:8]
    for i in range(5, 11):
        out |= _bit(word, 25 + (i - 5)) << i    # imm[10:5] <- instr[30:25]
    out |= _bit(word, 7) << 11                  # imm[11]   <- instr[7]
    for i in range(12, 32):
        out |= _bit(word, 31) << i              # imm[12] and sign
    return out


@cocotb.test()
async def test_imm_gen_store_split_fields(dut):
    """STORE builds imm from the split fields instr[31:25] and instr[11:7]."""
    # Offset 683 = (21 << 5) | 11: high field 21 and low field 11 are both
    # non-zero and distinct; the offset is positive (instr[31] = 0).
    # rs1 = x5 and rs2 = x6 are non-zero and differ from 11 and 21.
    program = assemble_rv32i("sw x6, 683(x5)\n")
    assert 0 in program, f"assembler returned no instruction at pc 0: {sorted(program)}"
    instr_value = program[0] & 0xFFFFFFFF

    low_field = (instr_value >> 7) & 0x1F
    high_field = (instr_value >> 25) & 0x7F
    rs1_field = (instr_value >> 15) & 0x1F
    rs2_field = (instr_value >> 20) & 0x1F

    # Stimulus preconditions.
    assert low_field != 0 and high_field != 0, (
        f"offset fields must be non-zero: low={low_field}, high={high_field}"
    )
    assert low_field != high_field, (
        f"offset fields must be distinct: low={low_field}, high={high_field}"
    )
    assert rs1_field != 0 and rs2_field != 0 and rs1_field != rs2_field, (
        f"rs1/rs2 must be non-zero and distinct: rs1={rs1_field}, rs2={rs2_field}"
    )
    assert rs1_field not in (low_field, high_field), (
        f"rs1 overlaps offset fields: rs1={rs1_field}, low={low_field}, high={high_field}"
    )
    assert rs2_field not in (low_field, high_field), (
        f"rs2 overlaps offset fields: rs2={rs2_field}, low={low_field}, high={high_field}"
    )
    assert ((instr_value >> 31) & 1) == 0, (
        f"instr[31] must be 0, instr=0x{instr_value:08X}"
    )

    expected_imm = _ref_s_format(instr_value)
    i_reading = _ref_i_format(instr_value)
    b_reading = _ref_b_format(instr_value)

    # The expected result must be distinguishable before driving.
    assert expected_imm != i_reading, (
        f"S result equals I reading: 0x{expected_imm:08X}"
    )
    assert expected_imm != b_reading, (
        f"S result equals B reading: 0x{expected_imm:08X}"
    )
    assert expected_imm != 0, "S result must be non-zero"
    assert (expected_imm & 0x1F) == low_field, (
        f"model low field mismatch: expected 0x{low_field:02X}, model 0x{expected_imm & 0x1F:02X}"
    )
    assert ((expected_imm >> 5) & 0x7F) == high_field, (
        f"model high field mismatch: expected 0x{high_field:02X}, "
        f"model 0x{(expected_imm >> 5) & 0x7F:02X}"
    )

    # Drive once, wait for settling, compare the full 32-bit imm.
    dut.instr.value = instr_value
    await Timer(1, unit="ns")

    observed_imm = int(dut.imm.value)
    assert observed_imm == expected_imm, (
        f"imm mismatch for instr=0x{instr_value:08X}: "
        f"expected 0x{expected_imm:08X}, observed 0x{observed_imm:08X}"
    )
    assert (observed_imm & 0x1F) == low_field, (
        f"imm[4:0] mismatch: expected 0x{low_field:02X}, observed 0x{observed_imm & 0x1F:02X}"
    )
    assert ((observed_imm >> 5) & 0x7F) == high_field, (
        f"imm[11:5] mismatch: expected 0x{high_field:02X}, "
        f"observed 0x{(observed_imm >> 5) & 0x7F:02X}"
    )
    assert (observed_imm >> 12) == 0, (
        f"imm[31:12] must be 0x00000: observed 0x{observed_imm >> 12:05X}"
    )
    assert observed_imm != i_reading, (
        f"imm equals the I-format reading 0x{i_reading:08X} of instr=0x{instr_value:08X}"
    )

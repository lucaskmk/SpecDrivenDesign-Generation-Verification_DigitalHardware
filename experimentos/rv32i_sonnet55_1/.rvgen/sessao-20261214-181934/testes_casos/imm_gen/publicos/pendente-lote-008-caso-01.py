import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def _bit(value, index):
    """Return bit `index` of an integer as 0 or 1."""
    return (value >> index) & 1


def _encode_b_type(imm, rs1, rs2, funct3, opcode=0x63):
    """Encode a B-type word from the spec bit table (imm must be even)."""
    imm &= 0x1FFF
    word = 0
    word |= _bit(imm, 12) << 31
    word |= ((imm >> 5) & 0x3F) << 25
    word |= (rs2 & 0x1F) << 20
    word |= (rs1 & 0x1F) << 15
    word |= (funct3 & 0x7) << 12
    word |= ((imm >> 1) & 0xF) << 8
    word |= _bit(imm, 11) << 7
    word |= opcode & 0x7F
    return word & 0xFFFFFFFF


def _ref_b_imm(instr):
    """Per-bit reference for the B immediate, built from the spec table."""
    out = 0
    # imm[0] is the constant 0 (nothing is assigned to it)
    for k in range(4):
        out |= _bit(instr, 8 + k) << (1 + k)     # imm[4:1]  <- instr[11:8]
    for k in range(6):
        out |= _bit(instr, 25 + k) << (5 + k)    # imm[10:5] <- instr[30:25]
    out |= _bit(instr, 7) << 11                  # imm[11]   <- instr[7]
    out |= _bit(instr, 31) << 12                 # imm[12]   <- instr[31]
    for k in range(13, 32):
        out |= _bit(instr, 31) << k              # imm[31:13] <- sign
    return out


def _ref_i_imm(instr):
    """Per-bit I reading of the same word (for distinctness checks)."""
    out = 0
    for k in range(12):
        out |= _bit(instr, 20 + k) << k
    for k in range(12, 32):
        out |= _bit(instr, 31) << k
    return out


def _ref_s_imm(instr):
    """Per-bit S reading of the same word (for distinctness checks)."""
    out = 0
    for k in range(5):
        out |= _bit(instr, 7 + k) << k
    for k in range(7):
        out |= _bit(instr, 25 + k) << (5 + k)
    for k in range(12, 32):
        out |= _bit(instr, 31) << k
    return out


def _build_stimulus():
    """Return the 'bne x21, x10, 3500' word.

    The assembler result is used only when it really encodes a B-type word
    with offset 3500; otherwise the word is built directly from the spec
    bit table, because the assembler may treat the operand differently.
    """
    intended = _encode_b_type(3500, 21, 10, 0x1)
    try:
        program = assemble_rv32i("bne x21, x10, 3500")
        candidate = program[0] if 0 in program else None
    except Exception:
        candidate = None
    if candidate is not None:
        candidate &= 0xFFFFFFFF
        if (candidate & 0x7F) == 0x63 and _ref_b_imm(candidate) == 3500:
            return candidate
    return intended


@cocotb.test()
async def test_imm_gen_branch_b_format_bit_mapping(dut):
    """B-format immediate: scattered fields, forced-zero imm[0], positive offset."""
    # Positive even offset: imm[11]=1, imm[10:5]=45, imm[4:1]=6 -> 3500.
    instr_value = _build_stimulus()

    # Initialize the input to a known value, then settle.
    dut.instr.value = 0
    await Timer(1, unit="ns")

    # Check the stimulus has the intended structure.
    assert _bit(instr_value, 31) == 0, "stimulus must have instr[31]=0"
    assert _bit(instr_value, 7) == 1, "stimulus must have instr[7]=1"
    f_4_1 = (instr_value >> 8) & 0xF
    f_10_5 = (instr_value >> 25) & 0x3F
    assert f_4_1 != 0 and f_10_5 != 0, "B fields instr[11:8], instr[30:25] must be non-zero"
    assert f_4_1 != f_10_5, "B fields must be distinct"

    expected_imm = _ref_b_imm(instr_value)
    i_reading = _ref_i_imm(instr_value)
    s_reading = _ref_s_imm(instr_value)

    # The expected B result must differ from the I reading, S reading and zero.
    assert expected_imm != i_reading, (
        f"B expected 0x{expected_imm:08X} equals I reading 0x{i_reading:08X}"
    )
    assert expected_imm != s_reading, (
        f"B expected 0x{expected_imm:08X} equals S reading 0x{s_reading:08X}"
    )
    assert expected_imm != 0, "B expected value must be non-zero"
    # Reference sanity: matches the requested offset.
    assert expected_imm == 3500, (
        f"reference model mismatch: expected 0x{3500:08X}, model 0x{expected_imm:08X}"
    )

    # Drive the word once and let it settle.
    dut.instr.value = instr_value
    await Timer(1, unit="ns")

    observed_imm = int(dut.imm.value)
    assert observed_imm == expected_imm, (
        f"imm mismatch for instr=0x{instr_value:08X}: "
        f"expected 0x{expected_imm:08X}, observed 0x{observed_imm:08X}"
    )

    # Field-level observations.
    assert _bit(observed_imm, 0) == 0, (
        f"imm[0] must be 0 although instr[7]=1: observed 0x{observed_imm:08X}"
    )
    assert _bit(observed_imm, 11) == _bit(instr_value, 7), (
        f"imm[11] must equal instr[7]: observed 0x{observed_imm:08X}"
    )
    assert ((observed_imm >> 1) & 0xF) == f_4_1, (
        f"imm[4:1] expected 0x{f_4_1:X}, observed 0x{(observed_imm >> 1) & 0xF:X}"
    )
    assert ((observed_imm >> 5) & 0x3F) == f_10_5, (
        f"imm[10:5] expected 0x{f_10_5:02X}, observed 0x{(observed_imm >> 5) & 0x3F:02X}"
    )
    assert (observed_imm >> 12) == 0, (
        f"imm[31:12] expected 0x00000, observed 0x{observed_imm >> 12:05X}"
    )
    assert observed_imm != i_reading, (
        f"imm 0x{observed_imm:08X} equals the I-format reading"
    )
    assert observed_imm != s_reading, (
        f"imm 0x{observed_imm:08X} equals the S-format reading"
    )

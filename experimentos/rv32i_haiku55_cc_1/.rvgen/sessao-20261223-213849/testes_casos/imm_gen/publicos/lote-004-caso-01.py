import cocotb
from cocotb.triggers import Timer


# ---------------------------------------------------------------------------
# Local helpers (this module is self-contained)
# ---------------------------------------------------------------------------

_OPCODE_OP_IMM = 0x13  # OP-IMM opcode, funct3 0x0 selects ADDI


def _parse_reg(token: str) -> int:
    """Parse a register token of the form xN with 0 <= N <= 31."""
    if len(token) < 2 or token[0] != "x" or not token[1:].isdigit():
        raise ValueError(f"invalid register token: {token!r}")
    index = int(token[1:], 10)
    if not 0 <= index <= 31:
        raise ValueError(f"register index out of range: {token!r}")
    return index


def assemble_rv32i(source: str) -> int:
    """Assemble one legal RV32I instruction from source text.

    Only the ADDI form used by this module is supported:
        addi xD, xS, imm
    where imm is a signed 12-bit decimal or hexadecimal literal.
    """
    text = source.strip().lower().replace(",", " ")
    parts = text.split()
    if len(parts) != 4 or parts[0] != "addi":
        raise ValueError(f"unsupported source for this helper: {source!r}")

    rd = _parse_reg(parts[1])
    rs1 = _parse_reg(parts[2])
    imm = int(parts[3], 0)
    if not -2048 <= imm <= 2047:
        raise ValueError(f"12-bit immediate out of range: {imm}")

    word = (
        ((imm & 0xFFF) << 20)  # I-field instr[31:20]
        | (rs1 << 15)          # rs1 instr[19:15]
        | (0x0 << 12)          # funct3 ADDI instr[14:12]
        | (rd << 7)            # rd instr[11:7]
        | _OPCODE_OP_IMM       # opcode instr[6:0]
    )
    return word & 0xFFFFFFFF


def _s_type_reference(word: int) -> int:
    """Independent S-type reference from the mapping table.

    imm[4:0]  = instr[11:7]
    imm[11:5] = instr[31:25]
    imm[31:12] = sign copies of instr[31]
    """
    raw = ((word >> 7) & 0x1F) | (((word >> 25) & 0x7F) << 5)
    if (word >> 31) & 0x1:
        raw |= 0xFFFFF000
    return raw & 0xFFFFFFFF


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_imm_gen_s_type_bit0_from_instr7(dut):
    """S-type selector "001" routes instr[7] to imm[0]; no other imm bit is set
    when the I-field of the same word is clear."""

    # Establish a known, deterministic input state before any assertion.
    # The component is purely combinational: no clock and no reset.
    dut.instr.value = 0x00000000
    dut.imm_sel.value = 0x0
    await Timer(1, unit="ns")

    # Legal addi word: rd = x1 (odd, so instr[7] = 1), immediate = 0 (I-field clear).
    word = assemble_rv32i("addi x1, x0, 0")

    # Confirm the witness properties before relying on them.
    assert (word >> 7) & 0x1 == 0x1, (
        f"witness instr[7]: expected 0x1, got {hex((word >> 7) & 0x1)}"
    )
    assert (word >> 20) & 0xFFF == 0x000, (
        f"witness I-field: expected 0x000, got {hex((word >> 20) & 0xFFF)}"
    )

    expected = _s_type_reference(word)
    assert expected == 0x00000001, (
        f"S-type reference for witness: expected 0x00000001, got {hex(expected)}"
    )

    # Drive the witness word and select S-type ("001"). Only the selector
    # differs from the I-type setup used during initialization.
    dut.instr.value = word
    dut.imm_sel.value = 0x1
    await Timer(1, unit="ns")

    observed = int(dut.imm.value)

    assert observed == 0x00000001, (
        f"S-type imm for instr 0x{word:08X}: expected 0x00000001, got {hex(observed)}"
    )
    assert observed & 0xFFFFFFFE == 0x00000000, (
        f"S-type imm bits 31:1 must be clear: expected 0x00000000, "
        f"got {hex(observed & 0xFFFFFFFE)}"
    )

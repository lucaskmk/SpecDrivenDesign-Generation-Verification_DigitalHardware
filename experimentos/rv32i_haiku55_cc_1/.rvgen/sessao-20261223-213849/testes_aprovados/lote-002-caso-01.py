import cocotb
from cocotb.triggers import Timer

# RV32I LUI (U-type) major opcode.
_LUI_OPCODE = 0x37

# imm_sel code for the U-type format ("011").
_SEL_U_TYPE = 0x3

# Fixed combinational settle delay (no clock, no reset).
_SETTLE_NS = 1


def assemble_rv32i(source: str) -> int:
    """Assemble one legal RV32I source line.

    Only the 'lui xN, imm20' form is supported, which is all this test needs.
    """
    text = source.strip().replace(",", " ")
    parts = text.split()
    if len(parts) != 3 or parts[0].lower() != "lui":
        raise ValueError(f"unsupported source line: {source!r}")

    rd_token = parts[1].lower()
    if not rd_token.startswith("x"):
        raise ValueError(f"invalid destination register: {parts[1]!r}")
    rd = int(rd_token[1:], 10)
    if not 0 <= rd <= 31:
        raise ValueError(f"register index out of range: {rd}")

    imm20 = int(parts[2], 0)
    if not 0 <= imm20 <= 0xFFFFF:
        raise ValueError(f"20-bit immediate out of range: {imm20}")

    return ((imm20 << 12) | (rd << 7) | _LUI_OPCODE) & 0xFFFFFFFF


@cocotb.test()
async def test_imm_gen_u_type_no_sign_extension(dut):
    """U-type immediate with the instruction sign bit set and the upper field clear.

    Only the upper 20 bits of the U field are placed in the result, the low
    12 bits are zero, and the sign bit is not replicated.
    """
    # Legal source: upper field instr[30:12] is clear, instr[31] is set.
    instr_word = assemble_rv32i("lui x1, 0x80000")

    # Precondition on the assembled word: bit 31 set, bits 30:12 clear.
    assert (instr_word >> 31) & 0x1 == 0x1, (
        f"precondition: expected instr[31] set, got instr 0x{instr_word:08X}"
    )
    assert (instr_word >> 12) & 0x7FFFF == 0x0, (
        f"precondition: expected instr[30:12] clear, got instr 0x{instr_word:08X}"
    )

    # Drive every input before reading the output.
    dut.instr.value = instr_word
    dut.imm_sel.value = _SEL_U_TYPE

    # Purely combinational DUT: wait a short settle delay, no clock edge.
    await Timer(_SETTLE_NS, unit="ns")

    observed = int(dut.imm.value)
    expected = 0x80000000

    assert observed == expected, (
        f"U-type no sign extension: expected 0x{expected:08X}, got 0x{observed:08X}"
    )

import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:  # helper exposed directly on the Python path
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


MASK32 = 0xFFFFFFFF
LUI_OPCODE = 0x37


def _first_word(assembled):
    """Return the first 32-bit instruction word from the assembler output."""
    if isinstance(assembled, int):
        return assembled & MASK32
    if isinstance(assembled, (bytes, bytearray)):
        assert len(assembled) >= 4, (
            f"assembler returned {len(assembled)} bytes, expected at least 0x4"
        )
        return int.from_bytes(bytes(assembled[0:4]), "little")
    if isinstance(assembled, dict):
        assert len(assembled) > 0, "assembler returned an empty program map"
        first_key = sorted(assembled.keys())[0]
        return _first_word(assembled[first_key])
    items = list(assembled)
    assert len(items) > 0, "assembler returned an empty program"
    first = items[0]
    if isinstance(first, (bytes, bytearray, list, tuple, dict)):
        return _first_word(first)
    if len(items) >= 4 and all(int(x) <= 0xFF for x in items[0:4]):
        # Sequence of little-endian bytes.
        return int.from_bytes(bytes(int(x) for x in items[0:4]), "little")
    return int(first) & MASK32


def _is_fully_resolved(value):
    """True when every bit of the sampled value is a plain 0 or 1."""
    text = str(value)
    return len(text) > 0 and all(ch in "01" for ch in text)


@cocotb.test()
async def test_alu_lui_passes_b_and_ignores_a(dut):
    """LUI (opcode 0x37) returns operand b on all 32 bits, ignoring operand a."""
    instr = _first_word(assemble_rv32imfcb_zicond_zicsr("lui x5, 0x12345\n"))

    opcode = instr & 0x7F
    rd_field = (instr >> 7) & 0x1F
    funct3 = (instr >> 12) & 0x7
    rs1_field = (instr >> 15) & 0x1F
    sh = (instr >> 20) & 0x1F
    funct7 = (instr >> 25) & 0x7F
    fields = (
        f"instr=0x{instr:08X} opcode=0x{opcode:02X} rd_field=0x{rd_field:02X} "
        f"funct3=0x{funct3:X} rs1_field=0x{rs1_field:02X} sh=0x{sh:02X} "
        f"funct7=0x{funct7:02X}"
    )

    # Stimulus sanity: the assembled word really is a LUI.
    assert opcode == LUI_OPCODE, (
        f"stimulus is not LUI: expected opcode=0x{LUI_OPCODE:02X} "
        f"observed opcode=0x{opcode:02X} ({fields})"
    )

    # Same distinguishing operand pair as the SUB/ADD/AND witnesses.
    a = 0xF0F000FF
    b = 0x00FF000F
    expected = b
    default_sum = (a + b) & MASK32

    # Reference-model sanity: b must be distinguishable from the default a + b.
    assert a != 0, f"operand a must be non-zero, observed a=0x{a:08X}"
    assert expected != default_sum, (
        f"operand pair does not distinguish LUI from the default sum: "
        f"a=0x{a:08X} b=0x{b:08X} b=0x{expected:08X} a+b=0x{default_sum:08X}"
    )

    dut.instr.value = instr & MASK32
    dut.a.value = a & MASK32
    dut.b.value = b & MASK32

    await Timer(1, unit="ns")

    raw = dut.result.value
    assert _is_fully_resolved(raw), (
        f"LUI result is not fully resolved: {fields} a=0x{a:08X} b=0x{b:08X} "
        f"expected=0x{expected:08X} observed={raw}"
    )
    observed = int(raw)

    assert observed == expected, (
        f"LUI mismatch (result must equal b): {fields} a=0x{a:08X} b=0x{b:08X} "
        f"expected=0x{expected:08X} observed=0x{observed:08X}"
    )
    assert observed != default_sum, (
        f"LUI returned the default sum a + b instead of b: {fields} "
        f"a=0x{a:08X} b=0x{b:08X} expected=0x{expected:08X} "
        f"observed=0x{observed:08X}"
    )

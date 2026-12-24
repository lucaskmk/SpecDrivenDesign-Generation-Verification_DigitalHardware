import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:  # pragma: no cover - fallback when the helper is on the path directly
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


MASK32 = 0xFFFFFFFF


def _first_word(assembled):
    """Return the first 32-bit instruction word from the assembler output."""
    if isinstance(assembled, bool):
        raise TypeError("unexpected boolean assembler output")
    if isinstance(assembled, int):
        return assembled & MASK32
    if isinstance(assembled, (bytes, bytearray)):
        assert len(assembled) >= 4, (
            f"assembler returned {len(assembled)} bytes, expected at least 0x4"
        )
        return int.from_bytes(bytes(assembled[0:4]), "little")
    if isinstance(assembled, dict):
        assert len(assembled) > 0, "assembler returned an empty mapping"
        int_keys = [k for k in assembled if isinstance(k, int) and not isinstance(k, bool)]
        if int_keys:
            return _first_word(assembled[min(int_keys)])
        for key in ("words", "text", "code", "rom", "program", "data"):
            if key in assembled:
                return _first_word(assembled[key])
        return _first_word(next(iter(assembled.values())))
    if isinstance(assembled, (list, tuple)):
        assert len(assembled) > 0, "assembler returned an empty sequence"
        return _first_word(assembled[0])
    for attr in ("words", "text", "code"):
        if hasattr(assembled, attr):
            return _first_word(getattr(assembled, attr))
    raise TypeError(f"unsupported assembler output type: {type(assembled)!r}")


@cocotb.test()
async def test_alu_op_funct3_111_selects_and(dut):
    """OP opcode, funct7 all zeros, funct3 0x7 selects AND (not ADD, not SUB)."""
    # Same register fields as the ADD/SUB witnesses: rd=x3, rs1=x1, rs2=x2.
    instr = _first_word(assemble_rv32imfcb_zicond_zicsr("and x3, x1, x2\n"))

    opcode = instr & 0x7F
    rd_field = (instr >> 7) & 0x1F
    funct3 = (instr >> 12) & 0x7
    rs1_field = (instr >> 15) & 0x1F
    sh = (instr >> 20) & 0x1F
    funct7 = (instr >> 25) & 0x7F

    # Stimulus sanity check: only funct3 differs from the ADD witness.
    assert opcode == 0x33, (
        f"stimulus opcode mismatch: instr=0x{instr:08X} expected=0x33 observed=0x{opcode:02X}"
    )
    assert funct3 == 0x7, (
        f"stimulus funct3 mismatch: instr=0x{instr:08X} expected=0x7 observed=0x{funct3:X}"
    )
    assert funct7 == 0x00, (
        f"stimulus funct7 mismatch: instr=0x{instr:08X} expected=0x00 observed=0x{funct7:02X}"
    )
    assert (rd_field, rs1_field, sh) == (0x3, 0x1, 0x2), (
        f"stimulus register fields mismatch: instr=0x{instr:08X} "
        f"expected rd=0x03 rs1=0x01 rs2=0x02 "
        f"observed rd=0x{rd_field:02X} rs1=0x{rs1_field:02X} rs2=0x{sh:02X}"
    )

    # Same distinguishing operand pair as the ADD and SUB witnesses.
    a = 0xF0F000FF
    b = 0x00FF000F

    # Independent reference: bit-by-bit AND.
    expected = 0
    for bit in range(32):
        if ((a >> bit) & 1) == 1 and ((b >> bit) & 1) == 1:
            expected |= 1 << bit
    ref_sum = (a + b) & MASK32
    ref_diff = (a - b) & MASK32

    # The operand pair must separate AND from ADD and from SUB.
    assert expected != ref_sum, (
        f"operand pair does not separate AND from ADD: a=0x{a:08X} b=0x{b:08X} "
        f"and=0x{expected:08X} sum=0x{ref_sum:08X}"
    )
    assert expected != ref_diff, (
        f"operand pair does not separate AND from SUB: a=0x{a:08X} b=0x{b:08X} "
        f"and=0x{expected:08X} diff=0x{ref_diff:08X}"
    )

    dut.instr.value = instr
    dut.a.value = a
    dut.b.value = b

    await Timer(1, unit="ns")

    raw = dut.result.value
    assert raw.is_resolvable, (
        f"AND result is not fully resolved: instr=0x{instr:08X} a=0x{a:08X} "
        f"b=0x{b:08X} expected=0x{expected:08X} observed={raw}"
    )
    observed = int(raw)

    fields = (
        f"instr=0x{instr:08X} opcode=0x{opcode:02X} funct3=0x{funct3:X} "
        f"funct7=0x{funct7:02X} sh=0x{sh:02X} rs1_field=0x{rs1_field:02X} "
        f"rd_field=0x{rd_field:02X} a=0x{a:08X} b=0x{b:08X}"
    )

    assert observed == expected, (
        f"AND mismatch: {fields} expected=0x{expected:08X} observed=0x{observed:08X} "
        f"(sum would be 0x{ref_sum:08X}, difference would be 0x{ref_diff:08X})"
    )
    assert observed != ref_sum, (
        f"AND returned the modular sum: {fields} expected=0x{expected:08X} "
        f"observed=0x{observed:08X}"
    )
    assert observed != ref_diff, (
        f"AND returned the modular difference: {fields} expected=0x{expected:08X} "
        f"observed=0x{observed:08X}"
    )

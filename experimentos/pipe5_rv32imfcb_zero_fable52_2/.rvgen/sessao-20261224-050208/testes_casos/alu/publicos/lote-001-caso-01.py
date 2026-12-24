import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:  # the assembler may be exposed as a top-level module
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


MASK32 = 0xFFFFFFFF


def _first_word(assembled):
    """Normalize the assembler output to the first 32-bit instruction word."""
    if isinstance(assembled, int):
        return assembled & MASK32
    if isinstance(assembled, (bytes, bytearray)):
        assert len(assembled) >= 4, (
            f"assembler returned {len(assembled)} bytes, expected at least 0x4"
        )
        return int.from_bytes(bytes(assembled[0:4]), "little")
    if isinstance(assembled, dict):
        assert len(assembled) > 0, "assembler returned an empty program map"
        return _first_word(assembled[min(assembled.keys())])
    if isinstance(assembled, (list, tuple)):
        assert len(assembled) > 0, "assembler returned an empty program"
        first = assembled[0]
        if isinstance(first, int) and all(
            isinstance(item, int) and 0 <= item <= 0xFF for item in assembled
        ) and len(assembled) >= 4 and len(assembled) % 4 == 0 and any(
            item != 0 for item in assembled[1:4]
        ) and len(assembled) == 4:
            # A 4-element list of byte-sized values is a little-endian byte list.
            return int.from_bytes(bytes(assembled[0:4]), "little")
        return _first_word(first)
    raise AssertionError(
        f"unsupported assembler output type: {type(assembled).__name__}"
    )


def _ref_add(a, b):
    """Independent reference: 32-bit modular sum."""
    return (a + b) % (1 << 32)


def _ref_sub(a, b):
    """Independent reference: 32-bit modular difference (SUB witness value)."""
    return (a - b) % (1 << 32)


@cocotb.test()
async def test_alu_add_funct7_zero_selects_sum(dut):
    """OP opcode, funct3 000, funct7 0000000 selects ADD: result = a + b (not a - b)."""
    # Legal register-register ADD between ordinary registers (same register
    # fields as the SUB witness; only funct7 differs).
    instr = _first_word(assemble_rv32imfcb_zicond_zicsr("add x3, x1, x2\n"))

    opcode = instr & 0x7F
    rd_field = (instr >> 7) & 0x1F
    funct3 = (instr >> 12) & 0x7
    rs1_field = (instr >> 15) & 0x1F
    sh = (instr >> 20) & 0x1F
    funct7 = (instr >> 25) & 0x7F

    fields = (
        f"instr=0x{instr:08X} funct7=0x{funct7:02X} sh=0x{sh:02X} "
        f"rs1_field=0x{rs1_field:02X} funct3=0x{funct3:X} "
        f"rd_field=0x{rd_field:02X} opcode=0x{opcode:02X}"
    )

    # Sanity of the stimulus: it must be the ADD row of the OP table.
    assert opcode == 0x33, f"expected opcode=0x33 observed opcode=0x{opcode:02X} ({fields})"
    assert funct3 == 0x0, f"expected funct3=0x0 observed funct3=0x{funct3:X} ({fields})"
    assert funct7 == 0x00, f"expected funct7=0x00 observed funct7=0x{funct7:02X} ({fields})"

    # Same distinguishing operand pair as the SUB witness.
    a = 0xF0F000FF
    b = 0x00FF000F

    expected = _ref_add(a, b)
    sub_value = _ref_sub(a, b)

    # The operand pair must separate ADD from SUB according to the reference.
    assert expected != sub_value, (
        f"operand pair does not separate ADD from SUB: a=0x{a:08X} b=0x{b:08X} "
        f"sum=0x{expected:08X} difference=0x{sub_value:08X}"
    )

    dut.instr.value = instr
    dut.a.value = a
    dut.b.value = b

    await Timer(1, unit="ns")

    assert dut.result.value.is_resolvable, (
        f"ADD result not resolvable: {fields} a=0x{a:08X} b=0x{b:08X} "
        f"expected=0x{expected:08X} observed={dut.result.value}"
    )
    observed = int(dut.result.value)

    assert observed == expected, (
        f"ADD mismatch: {fields} a=0x{a:08X} b=0x{b:08X} "
        f"expected=0x{expected:08X} observed=0x{observed:08X}"
    )
    assert observed != sub_value, (
        f"ADD returned the SUB value: {fields} a=0x{a:08X} b=0x{b:08X} "
        f"expected=0x{expected:08X} observed=0x{observed:08X} "
        f"sub_value=0x{sub_value:08X}"
    )

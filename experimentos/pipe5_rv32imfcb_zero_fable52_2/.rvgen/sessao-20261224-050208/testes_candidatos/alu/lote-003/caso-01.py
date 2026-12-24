import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:  # pragma: no cover - fallback for a flat test layout
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


MASK32 = 0xFFFFFFFF

OPCODE_OP_IMM = 0x13
FUNCT3_ADD = 0x0
FUNCT7_SUB_PATTERN = 0x20

# addi x3, x1, 1026: imm = 0x402, so instr(31:25) = 0x20 and instr(24:20) = 0x02,
# the same upper bits as the SUB witness (sub x3, x1, x2).
ADDI_SOURCE = "addi x3, x1, 1026\n"

# Same distinguishing operand pair used by the SUB and ADD witnesses.
OPERAND_A = 0xF0F000FF
OPERAND_B = 0x00FF000F


def _first_word(assembled):
    """Extract the first 32-bit instruction word from the assembler output."""
    if isinstance(assembled, int):
        return assembled & MASK32
    if isinstance(assembled, (bytes, bytearray)):
        assert len(assembled) >= 4, (
            f"assembler returned {len(assembled)} bytes, expected at least 0x4"
        )
        return int.from_bytes(bytes(assembled[0:4]), "little")
    if isinstance(assembled, dict):
        for key in ("words", "code", "program", "text"):
            if key in assembled:
                return _first_word(assembled[key])
        lowest = min(assembled.keys())
        return _first_word(assembled[lowest])
    for attr in ("words", "code", "program"):
        if hasattr(assembled, attr):
            return _first_word(getattr(assembled, attr))
    if isinstance(assembled, (list, tuple)):
        assert len(assembled) > 0, "assembler returned an empty program"
        return _first_word(assembled[0])
    raise AssertionError(
        f"unsupported assembler output type: {type(assembled).__name__}"
    )


def _fields(word):
    """Split an instruction word into the fields examined by the ALU."""
    return {
        "opcode": word & 0x7F,
        "rd": (word >> 7) & 0x1F,
        "funct3": (word >> 12) & 0x7,
        "rs1": (word >> 15) & 0x1F,
        "sh": (word >> 20) & 0x1F,
        "funct7": (word >> 25) & 0x7F,
    }


def _ref_add(a, b):
    """Independent 32-bit modular sum reference."""
    return (a + b) % (1 << 32)


def _ref_sub(a, b):
    """Independent 32-bit modular difference reference."""
    return (a + ((~b) & MASK32) + 1) % (1 << 32)


@cocotb.test()
async def test_alu_addi_upper_bits_alias_sub_pattern(dut):
    """ADDI whose immediate upper bits equal the SUB funct7 pattern is still a + b."""
    instr = _first_word(assemble_rv32imfcb_zicond_zicsr(ADDI_SOURCE))
    f = _fields(instr)
    field_text = (
        f"instr=0x{instr:08X} opcode=0x{f['opcode']:02X} funct3=0x{f['funct3']:X} "
        f"funct7=0x{f['funct7']:02X} sh=0x{f['sh']:02X} "
        f"rs1=0x{f['rs1']:02X} rd=0x{f['rd']:02X}"
    )

    # Stimulus preconditions, checked from the assembled word itself.
    assert f["opcode"] == OPCODE_OP_IMM, (
        f"stimulus is not OP-IMM: expected opcode=0x{OPCODE_OP_IMM:02X} "
        f"observed opcode=0x{f['opcode']:02X} ({field_text})"
    )
    assert f["funct3"] == FUNCT3_ADD, (
        f"stimulus is not ADDI: expected funct3=0x{FUNCT3_ADD:X} "
        f"observed funct3=0x{f['funct3']:X} ({field_text})"
    )
    assert f["funct7"] == FUNCT7_SUB_PATTERN, (
        f"stimulus upper bits do not alias SUB: expected "
        f"funct7=0x{FUNCT7_SUB_PATTERN:02X} observed funct7=0x{f['funct7']:02X} "
        f"({field_text})"
    )
    assert f["rs1"] != 0 and f["rd"] != 0, (
        f"stimulus must use ordinary non-zero registers: "
        f"rs1=0x{f['rs1']:02X} rd=0x{f['rd']:02X} ({field_text})"
    )

    a = OPERAND_A
    b = OPERAND_B
    expected_sum = _ref_add(a, b)
    sub_value = _ref_sub(a, b)

    # The operand pair must separate the sum from the difference.
    assert expected_sum != sub_value, (
        f"operand pair does not separate ADD from SUB: a=0x{a:08X} b=0x{b:08X} "
        f"sum=0x{expected_sum:08X} difference=0x{sub_value:08X}"
    )

    dut.instr.value = instr
    dut.a.value = a
    dut.b.value = b

    await Timer(1, unit="ns")

    raw = dut.result.value
    try:
        observed = int(raw)
    except ValueError:
        raise AssertionError(
            f"result is not fully resolved: observed={raw!s} "
            f"expected=0x{expected_sum:08X} {field_text} a=0x{a:08X} b=0x{b:08X}"
        )

    assert observed == expected_sum, (
        f"ADDI with SUB-like upper bits must be a + b: {field_text} "
        f"a=0x{a:08X} b=0x{b:08X} expected=0x{expected_sum:08X} "
        f"observed=0x{observed:08X}"
    )
    assert observed != sub_value, (
        f"ADDI with SUB-like upper bits returned the SUB value: {field_text} "
        f"a=0x{a:08X} b=0x{b:08X} expected=0x{expected_sum:08X} "
        f"observed=0x{observed:08X} sub_value=0x{sub_value:08X}"
    )

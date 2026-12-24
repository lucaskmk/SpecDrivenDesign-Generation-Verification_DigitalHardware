import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:  # fallback when the helper is exposed as a top-level module
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _first_word(assembled, nbytes):
    """Return the first assembled instruction as an integer of nbytes bytes."""
    mask = (1 << (8 * nbytes)) - 1
    obj = assembled
    if hasattr(obj, "words"):
        obj = obj.words
    if isinstance(obj, dict):
        if "words" in obj:
            obj = obj["words"]
        else:
            obj = [obj[key] for key in sorted(obj)]
    if isinstance(obj, (bytes, bytearray)):
        return int.from_bytes(bytes(obj[:nbytes]), "little") & mask
    if isinstance(obj, int):
        return obj & mask
    items = list(obj)
    assert len(items) >= 1, "assembler returned no instruction, expected at least 1"
    first = items[0]
    if isinstance(first, (tuple, list)):
        first = first[-1]
    if isinstance(first, (bytes, bytearray)):
        return int.from_bytes(bytes(first[:nbytes]), "little") & mask
    return int(first) & mask


def _fields(word):
    """Split a 32-bit I-type word into its fields."""
    return {
        "opcode": word & 0x7F,
        "rd": (word >> 7) & 0x1F,
        "funct3": (word >> 12) & 0x7,
        "rs1": (word >> 15) & 0x1F,
        "imm": (word >> 20) & 0xFFF,
    }


@cocotb.test()
async def test_c_li_selects_x0_source(dut):
    """C.LI x10, 1 expands to addi x10, x0, 1: same rd/imm as C.ADDI, rs1 = x0."""
    # Stimulus: legal compressed load-immediate, same rd (x10) and imm (1) as
    # the C.ADDI smoke witness, upper half of instr_in kept at zero.
    c_li = _first_word(assemble_rv32imfcb_zicond_zicsr("c.li x10, 1"), 2)
    # Expected canonical word: 32-bit add-immediate from x0.
    expected_word = _first_word(
        assemble_rv32imfcb_zicond_zicsr("addi x10, x0, 1"), 4
    )
    # Baseline: canonical expansion of the C.ADDI witness (addi x10, x10, 1).
    baseline_word = _first_word(
        assemble_rv32imfcb_zicond_zicsr("addi x10, x10, 1"), 4
    )

    # Sanity of the assembler-derived values against the contract tables.
    assert c_li == 0x4505, (
        "assembler C.LI x10, 1: expected 0x4505, observed 0x%04X" % c_li
    )
    assert expected_word == 0x00100513, (
        "assembler addi x10, x0, 1: expected 0x00100513, observed 0x%08X"
        % expected_word
    )
    assert baseline_word == 0x00150513, (
        "assembler addi x10, x10, 1: expected 0x00150513, observed 0x%08X"
        % baseline_word
    )

    stimulus = c_li & 0x0000FFFF
    dut.instr_in.value = stimulus
    await Timer(1, unit="ns")

    instr_out = int(dut.instr_out.value)
    is_compressed = int(dut.is_compressed.value)
    illegal = int(dut.illegal.value)

    assert is_compressed == 1, (
        "C.LI x10, 1 (instr_in=0x%08X): expected is_compressed=1, observed %d"
        % (stimulus, is_compressed)
    )
    assert illegal == 0, (
        "C.LI x10, 1 (instr_in=0x%08X): expected illegal=0, observed %d"
        % (stimulus, illegal)
    )
    assert instr_out == expected_word, (
        "C.LI x10, 1 (instr_in=0x%08X): expected instr_out=0x%08X "
        "(addi x10, x0, 1), observed 0x%08X" % (stimulus, expected_word, instr_out)
    )
    assert (instr_out & 0x3) == 0x3, (
        "C.LI x10, 1: expected instr_out(1:0)=0x3 (32-bit instruction), "
        "observed 0x%X" % (instr_out & 0x3)
    )

    got = _fields(instr_out)
    base = _fields(baseline_word)

    # Focal factor: the function selector changes only the source register.
    assert got["rs1"] == 0x00, (
        "C.LI x10, 1: expected rs1 field 0x00 (x0), observed 0x%02X" % got["rs1"]
    )
    assert base["rs1"] == base["rd"] == 0x0A, (
        "C.ADDI baseline: expected rs1 = rd = 0x0A, observed rs1=0x%02X rd=0x%02X"
        % (base["rs1"], base["rd"])
    )

    # Fields that must stay identical to the C.ADDI witness expansion.
    for name in ("rd", "imm", "funct3", "opcode"):
        assert got[name] == base[name], (
            "C.LI x10, 1: field %s expected 0x%X (same as C.ADDI witness), "
            "observed 0x%X" % (name, base[name], got[name])
        )

    # The only difference from the C.ADDI witness is the rs1 field (bits 19:15).
    diff = instr_out ^ baseline_word
    assert diff == 0x00050000, (
        "C.LI vs C.ADDI expansion: expected difference mask 0x00050000 "
        "(rs1 field only), observed 0x%08X" % diff
    )

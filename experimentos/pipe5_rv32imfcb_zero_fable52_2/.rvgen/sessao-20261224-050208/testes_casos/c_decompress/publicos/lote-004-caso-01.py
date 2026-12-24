import importlib
import builtins

import cocotb
from cocotb.triggers import Timer


def _load_assembler():
    """Locate the project assembler helper `assemble_rv32imfcb_zicond_zicsr`."""
    name = "assemble_rv32imfcb_zicond_zicsr"
    candidates = (
        "rvgen.riscv_asm",
        "riscv_asm",
        "rvgen",
        "rvgen.asm",
        "rvgen.assembler",
        "asm",
        "assembler",
    )
    for module_name in candidates:
        try:
            module = importlib.import_module(module_name)
        except Exception:
            continue
        func = getattr(module, name, None)
        if callable(func):
            return func
    func = globals().get(name) or getattr(builtins, name, None)
    assert callable(func), (
        "assembler helper %s not found in any known module" % name
    )
    return func


def _first_word(assembled):
    """Return the first little-endian 32-bit word of an assembler result."""
    if isinstance(assembled, int):
        return assembled & 0xFFFFFFFF
    if isinstance(assembled, (bytes, bytearray)):
        chunk = bytes(assembled[:4])
        return int.from_bytes(chunk, "little") & 0xFFFFFFFF
    if isinstance(assembled, dict):
        assert len(assembled) > 0, "assembler returned an empty mapping"
        return _first_word(assembled[min(assembled.keys())])
    if isinstance(assembled, (list, tuple)):
        assert len(assembled) > 0, "assembler returned an empty sequence"
        return _first_word(assembled[0])
    raise AssertionError(
        "unsupported assembler result type: %s" % type(assembled).__name__
    )


def _sign_extend_12(value):
    """Interpret a 12-bit field as a signed integer."""
    value &= 0xFFF
    return value - 0x1000 if value & 0x800 else value


@cocotb.test()
async def test_c_addi_negative_immediate_sign_extension(dut):
    """C.ADDI x10, -31 must expand to addi x10, x10, -31 with replicated sign bits."""
    assemble = _load_assembler()

    negative_imm = -31
    reg = 10

    # Stimulus and expected word, both from legal assembly source.
    ci_neg = _first_word(assemble("c.addi x10, -31")) & 0xFFFF
    expected = _first_word(assemble("addi x10, x10, -31"))
    # Smoke-witness words, used only as a comparison baseline.
    ci_pos = _first_word(assemble("c.addi x10, 1")) & 0xFFFF
    baseline = _first_word(assemble("addi x10, x10, 1"))

    # Sanity of the assembler-derived stimulus (not DUT coverage).
    assert (ci_neg & 0x3) == 0x1, (
        "stimulus is not a quadrant-1 compressed word: expected low bits 0x1, "
        "observed 0x%X (ci=0x%04X)" % (ci_neg & 0x3, ci_neg)
    )
    assert (ci_neg ^ ci_pos) == 0x1000, (
        "stimulus must differ from the smoke witness only in the compressed "
        "sign bit: expected difference 0x1000, observed 0x%04X"
        % (ci_neg ^ ci_pos)
    )
    assert (expected & 0x3) == 0x3 and (baseline & 0x3) == 0x3, (
        "assembler reference words must be 32-bit encodings: expected low bits "
        "0x3, observed 0x%X and 0x%X" % (expected & 0x3, baseline & 0x3)
    )

    # Single combinational presentation, upper half held at zero.
    dut.instr_in.value = ci_neg & 0x0000FFFF
    await Timer(1, unit="ns")

    instr_out = int(dut.instr_out.value)
    is_compressed = int(dut.is_compressed.value)
    illegal = int(dut.illegal.value)

    assert is_compressed == 1, (
        "C.ADDI x10, -31 (instr_in=0x%08X): expected is_compressed=1, "
        "observed %d" % (ci_neg, is_compressed)
    )
    assert illegal == 0, (
        "C.ADDI x10, -31 (instr_in=0x%08X): expected illegal=0, observed %d"
        % (ci_neg, illegal)
    )
    assert (instr_out & 0x3) == 0x3, (
        "expanded word must be marked as 32-bit: expected instr_out(1:0)=0x3, "
        "observed 0x%X (instr_out=0x%08X)" % (instr_out & 0x3, instr_out)
    )
    assert instr_out == expected, (
        "C.ADDI x10, -31 (instr_in=0x%08X): expected instr_out=0x%08X, "
        "observed 0x%08X" % (ci_neg, expected, instr_out)
    )

    # Decoded I-type immediate, read as signed.
    imm12 = (instr_out >> 20) & 0xFFF
    decoded = _sign_extend_12(imm12)
    assert decoded == negative_imm, (
        "decoded I-type immediate: expected %d (field 0x%03X), observed %d "
        "(field 0x%03X)" % (negative_imm, negative_imm & 0xFFF, decoded, imm12)
    )

    # Replicated upper immediate bits (instr_out 31:25) must all be one.
    upper = (instr_out >> 25) & 0x7F
    assert upper == 0x7F, (
        "replicated upper immediate bits instr_out(31:25): expected 0x7F, "
        "observed 0x%02X" % upper
    )

    # Low five immediate bits are routed unchanged from the compressed word.
    low5 = (instr_out >> 20) & 0x1F
    src_low5 = (ci_neg >> 2) & 0x1F
    assert low5 == src_low5 == 0x01, (
        "low five immediate bits instr_out(24:20): expected 0x01 (source "
        "0x%02X), observed 0x%02X" % (src_low5, low5)
    )

    # rs1 and rd both name x10; funct3 and opcode are those of ADDI.
    rs1 = (instr_out >> 15) & 0x1F
    rd = (instr_out >> 7) & 0x1F
    assert rs1 == reg and rd == reg, (
        "register fields: expected rs1=0x%02X and rd=0x%02X, observed "
        "rs1=0x%02X and rd=0x%02X" % (reg, reg, rs1, rd)
    )
    funct3 = (instr_out >> 12) & 0x7
    opcode = instr_out & 0x7F
    assert funct3 == 0x0 and opcode == 0x13, (
        "expected funct3=0x0 and opcode=0x13, observed funct3=0x%X and "
        "opcode=0x%02X" % (funct3, opcode)
    )

    # Difference from the positive-immediate baseline is confined to the
    # replicated upper immediate bits.
    diff = instr_out ^ baseline
    assert diff == 0xFE000000, (
        "difference from baseline expansion 0x%08X: expected 0xFE000000 "
        "(only instr_out(31:25)), observed 0x%08X" % (baseline, diff)
    )

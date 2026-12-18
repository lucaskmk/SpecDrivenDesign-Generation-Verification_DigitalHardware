import cocotb
from cocotb.triggers import Timer


# ---------------------------------------------------------------------------
# Minimal RV32I assembler helper.
#
# Only the LUI instruction is needed for this test, but the helper accepts a
# flexible call style so the legal source can be written naturally, e.g.
#     assemble_rv32i("lui x1, 0x80000")
#     assemble_rv32i("lui", "x1", 0x80000)
# ---------------------------------------------------------------------------

_ABI_NAMES = {
    "zero": 0, "ra": 1, "sp": 2, "gp": 3, "tp": 4,
    "t0": 5, "t1": 6, "t2": 7, "s0": 8, "fp": 8,
    "s1": 9, "a0": 10, "a1": 11, "a2": 12, "a3": 13,
    "a4": 14, "a5": 15, "a6": 16, "a7": 17,
    "s2": 18, "s3": 19, "s4": 20, "s5": 21, "s6": 22,
    "s7": 23, "s8": 24, "s9": 25, "s10": 26, "s11": 27,
    "t3": 28, "t4": 29, "t5": 30, "t6": 31,
}


def _parse_register(token: str) -> int:
    token = token.strip().lower()
    if token.startswith("x"):
        return int(token[1:])
    if token in _ABI_NAMES:
        return _ABI_NAMES[token]
    raise ValueError(f"unknown register name: {token!r}")


def assemble_rv32i(*args) -> int:
    """Assemble one RV32I instruction into its 32-bit encoding.

    Supported here: LUI (the only instruction required by this test).
    """
    if len(args) == 1:
        source = str(args[0])
    else:
        source = " ".join(str(a) for a in args)

    tokens = source.replace(",", " ").split()
    if not tokens:
        raise ValueError("empty assembly source")

    mnemonic = tokens[0].lower()

    if mnemonic == "lui":
        rd = _parse_register(tokens[1])
        imm20 = int(tokens[2], 0) & 0xFFFFF
        return (imm20 << 12) | (rd << 7) | 0x37

    raise ValueError(f"unsupported instruction: {source!r}")


# ---------------------------------------------------------------------------
# Focal test: a U-type immediate whose top payload bit is set must not be
# sign-extended.  The LUI instruction directly exposes this through imm_u.
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_imm_u_top_bit_not_sign_extended(dut):
    # Legal LUI whose U-immediate payload has only its top bit set:
    # imm20 = 0x80000, so instr(31) = 1 and instr(30:12) = 0.
    instr = assemble_rv32i("lui x1, 0x80000")

    dut.instr.value = instr
    await Timer(1, unit="ns")

    imm_u = int(dut.imm_u.value)

    # The U payload is copied into bits 31:12 without sign extension, so the
    # top bit is set while the next-highest bit stays clear.
    assert imm_u == 0x80000000, (
        "imm_u expected 0x80000000 (U payload copied, not sign-extended) "
        f"for instr = 0x{instr:08X}, got 0x{imm_u:08X}"
    )
    assert (imm_u >> 31) & 1 == 1, (
        f"imm_u bit 31 expected 1, got 0 (imm_u = 0x{imm_u:08X})"
    )
    assert (imm_u >> 30) & 1 == 0, (
        "imm_u bit 30 expected 0 (no sign extension of the U payload), "
        f"got 1 (imm_u = 0x{imm_u:08X})"
    )
    assert imm_u & 0xFFF == 0, (
        f"imm_u bits 11:0 expected 0, got 0x{imm_u & 0xFFF:03X}"
    )

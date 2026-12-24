"""Component test for imm_gen: a reserved imm_sel code yields zero.

Standalone: one test, no clock, no reset. The instruction word is produced
by assemble_rv32i from legal RV32I source. Only the public ports instr,
imm_sel and imm are driven or observed.
"""

import cocotb
from cocotb.triggers import Timer

# RV32I encoding constants used by the local assembler.
_OPCODE_OP_IMM = 0x13
_FUNCT3_ADDI = 0x0

# imm_gen selector codes (component contract).
_SEL_I_TYPE = 0x0
_SEL_RESERVED = 0x5  # "101"

_SETTLE_NS = 1


def _reg_index(token: str) -> int:
    """Return the architectural register number for a token such as 'x5'."""
    if not (token.startswith("x") and token[1:].isdigit()):
        raise ValueError(f"assemble_rv32i: unsupported register {token!r}")
    index = int(token[1:])
    if not 0 <= index <= 31:
        raise ValueError(f"assemble_rv32i: register out of range {token!r}")
    return index


def assemble_rv32i(source: str) -> int:
    """Assemble one legal RV32I instruction from source text.

    Supported form: 'addi xRD, xRS1, imm12' (imm12 in -2048..2047).
    Returns the 32-bit instruction word as an int.
    """
    mnemonic, _, operands = source.strip().partition(" ")
    if mnemonic.lower() != "addi":
        raise ValueError(f"assemble_rv32i: unsupported mnemonic {mnemonic!r}")

    fields = [field.strip() for field in operands.split(",")]
    if len(fields) != 3:
        raise ValueError(f"assemble_rv32i: expected 3 operands, got {len(fields)}")

    rd = _reg_index(fields[0])
    rs1 = _reg_index(fields[1])
    imm = int(fields[2], 0)
    if not -2048 <= imm <= 2047:
        raise ValueError(f"assemble_rv32i: immediate out of 12-bit range {imm}")

    return (
        ((imm & 0xFFF) << 20)
        | (rs1 << 15)
        | (_FUNCT3_ADDI << 12)
        | (rd << 7)
        | _OPCODE_OP_IMM
    )


@cocotb.test()
async def test_imm_gen_reserved_selector_yields_zero(dut):
    """A reserved imm_sel code gives imm = 0x00000000 for the I-type all-ones word."""
    # Legal source; its instr[31:20] field is all ones (0xFFF).
    instr_word = assemble_rv32i("addi x1, x0, -1")
    assert instr_word == 0xFFF00093, (
        f"assemble_rv32i: expected 0xFFF00093, got {hex(instr_word)}"
    )

    # Drive every input to a known value before the first read.
    dut.instr.value = instr_word
    dut.imm_sel.value = _SEL_I_TYPE

    # Support check: under the valid I-type selector this word gives a nonzero imm.
    await Timer(_SETTLE_NS, unit="ns")
    i_type_imm = int(dut.imm.value)
    assert i_type_imm == 0xFFFFFFFF, (
        f"I-type precondition: expected 0xFFFFFFFF, got {hex(i_type_imm)}"
    )

    # Coverage: change only the selector to a reserved code; instr is unchanged.
    dut.imm_sel.value = _SEL_RESERVED
    await Timer(_SETTLE_NS, unit="ns")
    observed = int(dut.imm.value)
    assert observed == 0x00000000, (
        f"Reserved imm_sel 0x5: expected 0x00000000, got {hex(observed)}"
    )

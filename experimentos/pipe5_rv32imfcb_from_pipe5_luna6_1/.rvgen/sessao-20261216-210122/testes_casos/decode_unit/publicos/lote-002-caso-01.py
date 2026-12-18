import re

import cocotb
from cocotb.triggers import Timer


def assemble_rv32imb_zicond(source):
    """Assemble a legal OP-IMM arithmetic instruction from source text."""
    match = re.fullmatch(
        r"\s*addi\s+x(\d+)\s*,\s*x(\d+)\s*,\s*(-?\d+)\s*",
        source,
        flags=re.IGNORECASE,
    )
    if match is None:
        raise ValueError(f"Unsupported or invalid assembly source: {source}")

    rd, rs1, immediate = (int(field) for field in match.groups())
    if not (0 <= rd <= 31 and 0 <= rs1 <= 31):
        raise ValueError("Register index is outside the RV32 register range")
    if not (-2048 <= immediate <= 2047):
        raise ValueError("ADDI immediate is outside the signed 12-bit range")

    # Encode the parsed legal ADDI source into its RV32 instruction word.
    return (
        ((immediate & 0xFFF) << 20)
        | (rs1 << 15)
        | (rd << 7)
        | 0x13
    )


@cocotb.test()
async def positive_i_immediate_boundary(dut):
    instruction = assemble_rv32imb_zicond("addi x3, x5, 2047")
    dut.instr.value = instruction
    dut.valid.value = 1

    await Timer(1, unit="ns")

    actual_imm_i = int(dut.imm_i.value)
    assert actual_imm_i & 0xFFF == 0x7FF, (
        f"Expected imm_i low 12 bits 0x7FF, observed 0x{actual_imm_i & 0xFFF:03X}"
    )
    assert actual_imm_i >> 12 == 0x00000, (
        f"Expected imm_i upper 20 bits 0x00000, observed 0x{actual_imm_i >> 12:05X}"
    )

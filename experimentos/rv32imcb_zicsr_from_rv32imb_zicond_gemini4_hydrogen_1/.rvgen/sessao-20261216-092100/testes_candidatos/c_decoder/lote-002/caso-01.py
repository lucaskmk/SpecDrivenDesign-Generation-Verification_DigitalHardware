import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


def _assemble_c16(asm_line: str) -> int:
    """Assemble a single RV32C instruction and return its 16-bit halfword."""
    assembled = assemble_rv32imcb_zicond_zicsr(asm_line)
    if isinstance(assembled, (bytes, bytearray)):
        return int.from_bytes(assembled[:2], "little")
    if isinstance(assembled, dict):
        first_key = min(assembled.keys())
        return int(assembled[first_key]) & 0xFFFF
    if isinstance(assembled, (list, tuple)):
        first = assembled[0]
        if isinstance(first, (bytes, bytearray)):
            return int.from_bytes(first[:2], "little")
        return int(first) & 0xFFFF
    return int(assembled) & 0xFFFF


def _encode_rtype(
    funct7: int, rs2: int, rs1: int, funct3: int, rd: int, opcode: int = 0x33
) -> int:
    """Build canonical 32-bit RV32I R-type encoding from integer fields."""
    return (
        ((funct7 & 0x7F) << 25)
        | ((rs2 & 0x1F) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    )


@cocotb.test()
async def test_c_decoder_q1_reg_reg_expansion(dut):
    """Verify Q1 C.SUB/C.XOR/C.OR/C.AND 3-bit register expansion to x8..x15."""
    # Each entry: (mnemonic, rd_and_rs1_index, rs2_index, funct7, funct3)
    # Distinct non-equal registers span x8..x15 (0x08..0x0F) in both fields.
    cases = [
        ("c.sub", 8, 9, 0x20, 0x0),
        ("c.xor", 9, 10, 0x00, 0x4),
        ("c.or", 10, 12, 0x00, 0x6),
        ("c.and", 11, 15, 0x00, 0x7),
        ("c.sub", 12, 8, 0x20, 0x0),
        ("c.xor", 13, 11, 0x00, 0x4),
        ("c.or", 14, 13, 0x00, 0x6),
        ("c.and", 15, 14, 0x00, 0x7),
    ]

    for mnemonic, rd_idx, rs2_idx, funct7, funct3 in cases:
        asm_src = f"{mnemonic} x{rd_idx}, x{rs2_idx}"
        ci_halfword = _assemble_c16(asm_src)
        expected_instr_32 = _encode_rtype(funct7, rs2_idx, rd_idx, funct3, rd_idx)

        dut.instr_raw.value = ci_halfword
        await Timer(1, unit="ns")

        observed_instr = int(dut.instr_32.value)
        observed_comp = int(dut.is_compressed.value)
        observed_illegal = int(dut.c_illegal.value)

        assert observed_comp == 1, (
            f"{asm_src} (instr_raw=0x{ci_halfword:08X}): "
            f"expected is_compressed=1, got {observed_comp}"
        )
        assert observed_illegal == 0, (
            f"{asm_src} (instr_raw=0x{ci_halfword:08X}): "
            f"expected c_illegal=0, got {observed_illegal}"
        )
        assert observed_instr == expected_instr_32, (
            f"{asm_src} (instr_raw=0x{ci_halfword:08X}): "
            f"expected instr_32=0x{expected_instr_32:08X}, "
            f"got 0x{observed_instr:08X}"
        )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def _bit(word, index):
    """Return bit `index` of a 32-bit word as 0 or 1."""
    return (word >> index) & 1


def _reference_u_imm(instr):
    """Build the U immediate per output bit: imm[11:0] = 0, imm[31:12] = instr[31:12]."""
    result = 0
    for out_bit in range(32):
        bit_value = 0 if out_bit < 12 else _bit(instr, out_bit)
        result |= bit_value << out_bit
    return result


def _reference_i_imm(instr):
    """Build the I immediate the same word would give: imm[11:0] = instr[31:20], upper bits = sign."""
    result = 0
    for out_bit in range(32):
        bit_value = _bit(instr, 20 + out_bit) if out_bit < 12 else _bit(instr, 31)
        result |= bit_value << out_bit
    return result


@cocotb.test()
async def test_imm_gen_lui_u_format_mapping(dut):
    """LUI: imm is instr[31:12] followed by 12 zero bits, with no sign extension."""
    # Upper 20-bit value 0x9A5C3: top bit set, mixed ones and zeros.
    program = assemble_rv32i("lui x13, 0x9A5C3")
    assert len(program) == 1, f"expected one assembled instruction, got {len(program)}"
    instr_value = int(list(program.values())[0]) & 0xFFFFFFFF

    # Stimulus checks: rd and instr[19:12] are non-zero, instr[31] is set.
    rd_field = (instr_value >> 7) & 0x1F
    mid_field = (instr_value >> 12) & 0xFF
    assert rd_field != 0, f"rd must be non-zero, got 0x{rd_field:X}"
    assert mid_field != 0, f"instr[19:12] must be non-zero, got 0x{mid_field:02X}"
    assert _bit(instr_value, 31) == 1, f"instr[31] must be 1 for instr=0x{instr_value:08X}"

    expected_u = _reference_u_imm(instr_value)
    expected_i = _reference_i_imm(instr_value)

    # The expected U result must differ from the I-format result of the same word.
    assert expected_u != expected_i, (
        f"U and I references must differ: both are 0x{expected_u:08X} "
        f"for instr=0x{instr_value:08X}"
    )
    assert expected_u == (instr_value & 0xFFFFF000), (
        f"reference mismatch: model 0x{expected_u:08X}, "
        f"instr[31:12] followed by 0x000 is 0x{instr_value & 0xFFFFF000:08X}"
    )

    dut.instr.value = instr_value
    await Timer(1, unit="ns")

    observed_imm = int(dut.imm.value)

    assert observed_imm == expected_u, (
        f"imm mismatch for LUI instr=0x{instr_value:08X}: "
        f"expected 0x{expected_u:08X}, observed 0x{observed_imm:08X}"
    )
    assert (observed_imm & 0xFFF) == 0x0, (
        f"imm[11:0] must be 0x000 for LUI instr=0x{instr_value:08X} "
        f"(rd=0x{rd_field:X}, instr[19:12]=0x{mid_field:02X}), "
        f"observed 0x{observed_imm & 0xFFF:03X}"
    )
    assert observed_imm != expected_i, (
        f"imm must differ from the I-format value 0x{expected_i:08X} "
        f"for instr=0x{instr_value:08X}, observed 0x{observed_imm:08X}"
    )

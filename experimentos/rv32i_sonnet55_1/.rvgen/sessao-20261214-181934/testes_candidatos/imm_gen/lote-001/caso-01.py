import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def _sext(value, bits):
    """Sign-extend an unsigned value of the given width to a 32-bit unsigned."""
    sign = 1 << (bits - 1)
    return ((value ^ sign) - sign) & 0xFFFFFFFF


@cocotb.test()
async def test_imm_gen_op_class_no_immediate(dut):
    """An OP (register-register) opcode carries no immediate: imm must be 0x00000000
    even though the payload bits would give a non-zero I-type immediate."""
    # Legal R-type instruction with non-zero rd, rs1, rs2 and funct7 (payload bits set).
    program = assemble_rv32i("sub x31, x31, x31")
    assert len(program) == 1, f"expected one assembled word, got {len(program)}"
    instr_value = int(list(program.values())[0]) & 0xFFFFFFFF

    # Sanity: the assembled word is in the OP class (opcode 0x33) with a non-zero payload.
    opcode = instr_value & 0x7F
    payload = instr_value >> 7
    assert opcode == 0x33, f"expected OP opcode 0x33, got 0x{opcode:02X}"
    assert payload != 0, f"payload instr[31:7] must be non-zero, instr=0x{instr_value:08X}"

    # Reference: the same payload under an I-type opcode would give a non-zero immediate.
    would_be_i_imm = _sext((instr_value >> 20) & 0xFFF, 12)
    assert would_be_i_imm != 0x00000000, (
        f"payload must give a non-zero I-type imm: instr=0x{instr_value:08X}, "
        f"I-type imm=0x{would_be_i_imm:08X}"
    )

    # Expected value for an opcode without immediate.
    expected_imm = 0x00000000
    assert expected_imm != would_be_i_imm, (
        f"expected values must differ: 0x{expected_imm:08X} vs 0x{would_be_i_imm:08X}"
    )

    dut.instr.value = instr_value
    await Timer(1, unit="ns")

    observed_imm = int(dut.imm.value)
    assert observed_imm == expected_imm, (
        f"imm mismatch for OP-class instr=0x{instr_value:08X}: "
        f"expected 0x{expected_imm:08X}, observed 0x{observed_imm:08X}"
    )

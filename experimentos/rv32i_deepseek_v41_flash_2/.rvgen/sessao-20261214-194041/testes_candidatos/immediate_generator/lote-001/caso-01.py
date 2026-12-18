import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_u_no_sign_extension(dut):
    """Combinational test: imm_u copies instr(31:12) and zeroes instr(11:0)."""
    # Assemble a legal U-type instruction (lui) with bit 31 set,
    # several data bits set in instr(31:12), and instr(11) = 1.
    program = assemble_rv32i("lui x16, 0xABCDE")
    instr_word = program[0]  # single instruction at pc=0

    # Drive the instruction word.
    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    # Expected imm_u per contract: imm_u(31:12) = instr(31:12), imm_u(11:0) = 0.
    expected_imm_u = instr_word & 0xFFFFF000

    observed = int(dut.imm_u.value)
    assert observed == expected_imm_u, (
        f"expected imm_u = 0x{expected_imm_u:08X} for instr = 0x{instr_word:08X}, "
        f"observed 0x{observed:08X}"
    )

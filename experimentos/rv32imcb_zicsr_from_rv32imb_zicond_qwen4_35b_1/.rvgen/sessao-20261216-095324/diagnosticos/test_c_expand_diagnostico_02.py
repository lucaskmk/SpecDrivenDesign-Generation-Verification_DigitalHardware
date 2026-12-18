import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_addi_x8_zero_expansion(dut):
    """Diagnostic: C.ADDI x8, #0 (ci = 0x0401) must expand to addi x8, x8, 0."""
    # Quadrant 1, funct3 = 000, rd = rs1 = x8, ci(12) = 0, ci(6:2) = 00000.
    # Canonical expansion: imm = 0x000, rs1 = 01000, funct3 = 000, rd = 01000,
    # opcode = 0010011  ->  0x00040413.  is_compr = 1, illegal = 0.
    dut.instr_fetch.value = 0x00000401
    await Timer(1, unit="ns")

    exp = (1, 0, 0x00040413)  # (is_compr, illegal, instr32)
    obs = (int(dut.is_compr.value), int(dut.illegal.value), int(dut.instr32.value))

    assert obs == exp, (
        f"ci=0x00000401 (C.ADDI x8,#0): expected (is_compr=1, illegal=0, "
        f"instr32=0x{exp[2]:08X}), observed (is_compr={obs[0]}, illegal={obs[1]}, "
        f"instr32=0x{obs[2]:08X})"
    )

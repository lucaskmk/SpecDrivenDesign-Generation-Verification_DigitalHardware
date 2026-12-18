import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_i_sign_extension(dut):
    """Combinational smoke test: imm_i sign-extends instr(31:20) from instr(31)."""
    dut.instr.value = 0x80000000
    await Timer(1, unit="ns")
    assert int(dut.imm_i.value) == 0xFFFFF800, (
        "expected imm_i = 0xFFFFF800 for instr = 0x80000000, "
        f"observed 0x{int(dut.imm_i.value):08X}"
    )

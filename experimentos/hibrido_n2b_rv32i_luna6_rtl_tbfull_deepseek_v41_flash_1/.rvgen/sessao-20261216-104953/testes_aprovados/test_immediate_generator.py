import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_i_sign_extension(dut):
    """Drive instr = 0xFFFFFFFF and check imm_i sign-extends instr(31 downto 20)."""
    dut.instr.value = 0xFFFFFFFF
    await Timer(1, unit="ns")
    assert int(dut.imm_i.value) == 0xFFFFFFFF, (
        f"imm_i expected 0xFFFFFFFF, observed 0x{int(dut.imm_i.value):08X}"
    )

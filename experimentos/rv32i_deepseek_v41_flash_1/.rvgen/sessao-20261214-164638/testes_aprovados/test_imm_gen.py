import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_i_sign_extended_extraction(dut):
    """Drive instr = 0xAA000D00 and check imm_i = 0xFFFFFAA0."""
    dut.instr.value = 0xAA000D00
    await Timer(1, unit="ns")
    assert int(dut.imm_i.value) == 0xFFFFFAA0, (
        f"imm_i: expected 0xFFFFFAA0, observed 0x{int(dut.imm_i.value):08X}"
    )

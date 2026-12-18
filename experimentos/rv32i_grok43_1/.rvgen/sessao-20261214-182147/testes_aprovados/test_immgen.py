import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_immgen(dut):
    dut.instr.value = 0xFFF00000
    dut.imm_type.value = 0b000
    await Timer(1, unit="ns")
    assert int(dut.imm.value) == 0xFFFFFFFF

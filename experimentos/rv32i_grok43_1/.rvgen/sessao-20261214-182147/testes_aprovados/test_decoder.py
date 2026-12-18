import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_opcode(dut):
    dut.instr.value = 0x00000013
    await Timer(1, unit="ns")
    assert int(dut.opcode.value) == 0x13

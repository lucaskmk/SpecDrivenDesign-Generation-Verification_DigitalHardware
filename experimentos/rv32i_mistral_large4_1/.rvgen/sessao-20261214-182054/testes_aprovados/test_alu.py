import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def alu_smoke(dut):
    # Drive all inputs to known values: ADD with wrap-around
    dut.a.value = 0xFFFFFFFF
    dut.b.value = 0x00000001
    dut.alu_ctrl.value = 0x0  # ADD
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000000, f"expected 0x00000000, got {hex(int(dut.result.value))}"

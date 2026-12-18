import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fence_decodes_as_nop(dut):
    dut.valid.value = 1
    dut.instr.value = 0x0000000F
    await Timer(1, unit="ns")

    observed = int(dut.operation.value)
    assert observed == 0x01, f"Expected operation 0x01, observed 0x{observed:02X}"

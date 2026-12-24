import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_add(dut):
    """ADD (code 0) drives a + b onto result."""
    dut.op.value = 0x00
    dut.a.value = 0x90F0C3A5
    dut.b.value = 0x3CA50F07
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0xCD95D2AC, (
        f"ADD: expected 0xCD95D2AC, observed 0x{observed:08X}"
    )

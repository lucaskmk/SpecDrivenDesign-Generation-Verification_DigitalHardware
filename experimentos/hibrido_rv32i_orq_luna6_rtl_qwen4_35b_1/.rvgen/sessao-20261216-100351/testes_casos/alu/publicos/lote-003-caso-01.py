import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_sub_underflow_wraps(dut):
    dut.a.value = 0x00000000
    dut.b.value = 0x00000001
    dut.alu_op.value = 0x1

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0xFFFFFFFF, (
        f"Expected SUB result 0xFFFFFFFF, observed 0x{observed:08X}"
    )

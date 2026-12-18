import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add(dut):
    # Drive every input to a known value: ADD of 0x00000001 and 0x00000002.
    dut.operand_a.value = 0x00000001
    dut.operand_b.value = 0x00000002
    dut.operation.value = 0x0
    await Timer(1, unit="ns")
    observed = int(dut.result.value)
    assert observed == 0x00000003, (
        f"ADD expected result 0x00000003, observed 0x{observed:08X}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_bitwise_and(dut):
    # Drive all input ports to known values.
    operand_a_val = 0xF0F0F0F0
    operand_b_val = 0x0FF00FF0
    dut.operand_a.value = operand_a_val
    dut.operand_b.value = operand_b_val
    # Operation code "0101" selects bitwise AND.
    dut.operation.value = 0x5

    # Wait for combinational propagation (no clock in this component).
    await Timer(1, unit="ns")

    expected = operand_a_val & operand_b_val
    observed = int(dut.result.value)

    assert observed == expected, (
        f"bitwise AND result: expected {expected:#010x}, observed {observed:#010x}"
    )

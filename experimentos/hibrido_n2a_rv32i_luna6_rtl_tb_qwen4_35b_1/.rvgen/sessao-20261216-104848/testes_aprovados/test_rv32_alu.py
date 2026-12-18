import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_add_smoke(dut):
    # rv32_alu is purely combinational: no clock, no reset.
    # Drive every input to a known value and check one direct
    # input-to-output relation: ADD (operation = 0x0) of
    # operand_a = 0x0000000F and operand_b = 0x00000003 -> 0x00000012.
    dut.operand_a.value = 0x0000000F
    dut.operand_b.value = 0x00000003
    dut.operation.value = 0x0

    # Wait for combinational propagation (no clock edge is applied).
    await Timer(1, unit="ns")

    assert int(dut.result.value) == 0x00000012, (
        f"expected ADD result 0x00000012, observed {int(dut.result.value):08X}"
    )

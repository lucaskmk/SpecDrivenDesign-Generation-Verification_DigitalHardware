import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add(dut):
    # Drive all inputs to known values: ADD (alu_sel=0x0), 5 + 3 = 8
    dut.op_a.value = 0x00000005
    dut.op_b.value = 0x00000003
    dut.alu_sel.value = 0x0
    await Timer(1, unit="ns")
    expected = 0x00000008
    observed = int(dut.result.value)
    assert observed == expected, (
        f"ADD result mismatch: expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

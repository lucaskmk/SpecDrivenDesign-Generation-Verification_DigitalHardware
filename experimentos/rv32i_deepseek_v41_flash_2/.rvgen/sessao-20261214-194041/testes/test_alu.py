import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add_smoke(dut):
    """Smoke test: ADD (alu_op=0x0) of 0x00000001 and 0x00000002 gives 0x00000003."""
    dut.a.value = 0x00000001
    dut.b.value = 0x00000002
    dut.alu_op.value = 0x0
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x00000003, (
        f"ADD: expected result 0x00000003, observed 0x{int(dut.result.value):08X}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_redirect_selects_target(dut):
    dut.load_use_hazard.value = 0
    dut.div_pending.value = 0
    dut.redirect.value = 1
    dut.pc_sequential.value = 0x00000004
    dut.redirect_target.value = 0x00000100

    await Timer(1, unit="ns")

    assert int(dut.pc_next.value) == 0x00000100, (
        f"Expected pc_next=0x00000100, observed 0x{int(dut.pc_next.value):08X}"
    )

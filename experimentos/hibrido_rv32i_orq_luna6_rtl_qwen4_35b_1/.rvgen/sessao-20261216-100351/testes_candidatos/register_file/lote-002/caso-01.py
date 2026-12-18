import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_enabled_write_updates_selected_register_after_edge(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x07
    dut.rs2_addr.value = 0x07
    dut.rd_addr.value = 0x07
    dut.rd_data.value = 0xA5C37E19
    dut.rd_write.value = 0
    await Timer(1, unit="ns")

    reset_observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert reset_observed == (0x00000000, 0x00000000), (
        "expected reset outputs (0x00000000, 0x00000000), "
        f"observed ({reset_observed[0]:#010x}, {reset_observed[1]:#010x})"
    )

    dut.rst.value = 0
    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()
    await FallingEdge(dut.clk)

    dut.rd_addr.value = 0x07
    dut.rd_data.value = 0xA5C37E19
    dut.rd_write.value = 1
    await Timer(1, unit="ns")

    before_edge = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert before_edge == (0x00000000, 0x00000000), (
        "expected selected outputs to retain (0x00000000, 0x00000000) "
        f"before the write edge, observed ({before_edge[0]:#010x}, "
        f"{before_edge[1]:#010x})"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    after_edge = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert after_edge == (0xA5C37E19, 0xA5C37E19), (
        "expected selected outputs (0xA5C37E19, 0xA5C37E19) "
        f"after the write edge, observed ({after_edge[0]:#010x}, "
        f"{after_edge[1]:#010x})"
    )

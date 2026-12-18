import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_synchronous_write_timing(dut):
    destination = 0x0B
    old_value = 0x13579BDF
    new_value = 0x2468ACE0

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = destination
    dut.rs2_addr.value = destination
    dut.rd_addr.value = destination
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    dut.wb_forward_enable.value = 0
    dut.wb_forward_addr.value = 0x00
    dut.wb_forward_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.rd_data.value = old_value
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    old_observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert old_observed == (old_value, old_value), (
        f"expected both read ports to show the seeded value "
        f"0x{old_value:08X}, observed rs1_data=0x{old_observed[0]:08X} "
        f"and rs2_data=0x{old_observed[1]:08X}"
    )

    dut.rd_data.value = new_value
    await Timer(1, unit="ns")

    before_commit = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert before_commit == (old_value, old_value), (
        f"before the write commits, expected both read ports to show "
        f"0x{old_value:08X}, observed rs1_data=0x{before_commit[0]:08X} "
        f"and rs2_data=0x{before_commit[1]:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    after_commit = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert after_commit == (new_value, new_value), (
        f"after the write commits, expected both read ports to show "
        f"0x{new_value:08X}, observed rs1_data=0x{after_commit[0]:08X} "
        f"and rs2_data=0x{after_commit[1]:08X}"
    )

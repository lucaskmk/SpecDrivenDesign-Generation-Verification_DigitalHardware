import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_mem_wb_between_edge_stability(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.valid_in.value = 1
    dut.rd_addr_in.value = 0x15
    dut.reg_write_in.value = 1
    dut.write_data_in.value = 0xA5963C7E

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    await FallingEdge(dut.clk)
    dut.write_data_in.value = 0x12345678
    await Timer(1, unit="ns")

    expected = (1, 0x15, 1, 0xA5963C7E)
    observed = (
        int(dut.valid_out.value),
        int(dut.rd_addr_out.value),
        int(dut.reg_write_out.value),
        int(dut.write_data_out.value),
    )
    assert observed == expected, (
        "Expected outputs to retain the captured record "
        "(1, 0x15, 1, 0xA5963C7E) after the input data changed; "
        f"observed ({observed[0]}, 0x{observed[1]:02X}, "
        f"{observed[2]}, 0x{observed[3]:08X})"
    )

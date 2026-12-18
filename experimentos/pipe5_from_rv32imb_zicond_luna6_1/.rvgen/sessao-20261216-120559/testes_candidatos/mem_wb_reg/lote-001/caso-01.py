import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_invalid_input_suppresses_write_enable(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.valid_in.value = 0
    dut.rd_addr_in.value = 0x15
    dut.reg_write_in.value = 1
    dut.write_data_in.value = 0xA5963C7E

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await FallingEdge(dut.clk)
    dut.valid_in.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.valid_out.value) == 1, (
        "Expected valid_out=1 after a valid, write-enabled capture; "
        f"observed {int(dut.valid_out.value)}"
    )
    assert int(dut.reg_write_out.value) == 1, (
        "Expected reg_write_out=1 after a valid, write-enabled capture; "
        f"observed {int(dut.reg_write_out.value)}"
    )

    await FallingEdge(dut.clk)
    dut.valid_in.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.valid_out.value) == 0, (
        "Expected valid_out=0 for invalid input; "
        f"observed {int(dut.valid_out.value)}"
    )
    assert int(dut.reg_write_out.value) == 0, (
        "Expected reg_write_out=0 for invalid input with reg_write_in=1; "
        f"observed {int(dut.reg_write_out.value)}"
    )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_valid_record_captured_without_write_request(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.valid_in.value = 0
    dut.rd_addr_in.value = 0x00
    dut.reg_write_in.value = 0
    dut.write_data_in.value = 0x00000000

    await Timer(1, unit="ns")
    dut.rst.value = 0

    dut.valid_in.value = 1
    dut.rd_addr_in.value = 0x15
    dut.reg_write_in.value = 0
    dut.write_data_in.value = 0xA5963C7E

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = (
        int(dut.valid_out.value),
        int(dut.reg_write_out.value),
        int(dut.rd_addr_out.value),
        int(dut.write_data_out.value),
    )
    expected = (1, 0, 0x15, 0xA5963C7E)
    assert observed == expected, (
        "Expected valid record with write disabled to capture "
        "(valid=1, reg_write=0, rd_addr=0x15, write_data=0xA5963C7E); "
        f"observed (valid={observed[0]}, reg_write={observed[1]}, "
        f"rd_addr=0x{observed[2]:02X}, write_data=0x{observed[3]:08X})"
    )

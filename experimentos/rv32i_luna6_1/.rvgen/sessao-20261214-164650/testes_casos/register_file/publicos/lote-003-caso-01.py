import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_disabled_write_preserves_selected_register(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x07
    dut.rs2_addr.value = 0x07
    dut.rd_addr.value = 0x07
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    established_value = 0x12345678
    dut.rd_data.value = established_value
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (established_value, established_value), (
        f"Expected preload reads (0x{established_value:08X}, "
        f"0x{established_value:08X}), observed "
        f"(0x{observed[0]:08X}, 0x{observed[1]:08X})"
    )

    dut.rd_data.value = 0xDEADBEEF
    dut.rd_write.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = (int(dut.rs1_data.value), int(dut.rs2_data.value))
    assert observed == (established_value, established_value), (
        f"Expected disabled write to preserve x7 at 0x{established_value:08X}; "
        f"observed reads (0x{observed[0]:08X}, 0x{observed[1]:08X})"
    )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_rs2_async_reads_initialized_nonzero_register(dut):
    register_index = 0x0D
    register_value = 0x5A3C91E7

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = register_index
    dut.rs2_addr.value = register_index
    dut.rd_we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    dut.rd_we.value = 1
    dut.rd_addr.value = register_index
    dut.rd_data.value = register_value
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    dut.rs1_addr.value = register_index
    dut.rs2_addr.value = register_index
    await Timer(1, unit="ns")

    observed_rs1 = int(dut.rs1_data.value)
    observed_rs2 = int(dut.rs2_data.value)

    assert observed_rs2 == register_value, (
        f"Expected rs2_data=0x{register_value:08X}, "
        f"observed 0x{observed_rs2:08X}"
    )
    assert observed_rs1 == observed_rs2, (
        f"Expected same-address reads to match at 0x{register_value:08X}, "
        f"observed rs1_data=0x{observed_rs1:08X} "
        f"and rs2_data=0x{observed_rs2:08X}"
    )

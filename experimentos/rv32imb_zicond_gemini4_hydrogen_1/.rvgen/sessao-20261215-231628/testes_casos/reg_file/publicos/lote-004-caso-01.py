import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_rs2_read(dut):
    """Verify that rs2_data outputs the non-zero 32-bit value stored in rs2_addr when reset is inactive."""
    target_reg = 0x05
    expected_value = 0xA5A51234

    dut.clk.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = target_reg
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.reg_write.value = 0
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = target_reg
    dut.rd_addr.value = target_reg
    dut.rd_data.value = expected_value
    dut.reg_write.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs2_data.value)
    assert observed == expected_value, (
        f"Expected rs2_data=0x{expected_value:08X} for rs2_addr=0x{target_reg:02X}, "
        f"got 0x{observed:08X}"
    )

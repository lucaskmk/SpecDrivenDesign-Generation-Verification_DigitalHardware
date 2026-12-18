import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_sync_write_rs1_read(dut):
    """Verify synchronous write to a non-zero register is observable on rs1_data."""
    target_reg = 0x05
    write_val = 0xA5A55A5A

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = target_reg
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.reg_write.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    dut.rst.value = 0

    dut.rs1_addr.value = target_reg
    dut.rd_addr.value = target_reg
    dut.rd_data.value = write_val
    dut.reg_write.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == write_val, (
        f"Expected rs1_data=0x{write_val:08X} for register 0x{target_reg:02X}, "
        f"got 0x{observed:08X}"
    )

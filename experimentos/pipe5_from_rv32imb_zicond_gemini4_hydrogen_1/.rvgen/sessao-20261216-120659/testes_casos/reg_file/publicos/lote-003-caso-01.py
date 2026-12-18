import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_write_enable_gating(dut):
    """Verify that reg_write = 0 preserves stored register state across a rising clock edge."""
    target_reg = 0x05
    initial_val = 0x12345678
    blocked_val = 0xCAFEBABE

    dut.clk.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Initialize all inputs and apply asynchronous reset
    dut.rst.value = 1
    dut.rs1_addr.value = target_reg
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = target_reg
    dut.rd_data.value = 0x00000000
    dut.reg_write.value = 0
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support sequence: synchronously write a non-zero value to target_reg
    dut.rd_addr.value = target_reg
    dut.rd_data.value = initial_val
    dut.reg_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    stored = int(dut.rs1_data.value)
    assert stored == initial_val, (
        f"Support write failed for register 0x{target_reg:02X}: "
        f"expected rs1_data=0x{initial_val:08X}, got 0x{stored:08X}"
    )

    # Focal stimulus: drive distinct rd_data targeting target_reg with reg_write deasserted
    dut.reg_write.value = 0
    dut.rd_addr.value = target_reg
    dut.rd_data.value = blocked_val
    dut.rs1_addr.value = target_reg
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == initial_val, (
        f"Write gating failed with reg_write=0 on register 0x{target_reg:02X}: "
        f"expected preserved rs1_data=0x{initial_val:08X}, got 0x{observed:08X}"
    )

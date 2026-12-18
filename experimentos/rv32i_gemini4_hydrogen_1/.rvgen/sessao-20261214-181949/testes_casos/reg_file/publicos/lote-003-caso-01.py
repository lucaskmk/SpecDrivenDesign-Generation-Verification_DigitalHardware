import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_write_enable_gating(dut):
    target_reg = 0x05
    stored_val = 0xA55A1234
    candidate_val = 0x5AA5FEDC

    # Drive all inputs to known initial values before starting clock or reading outputs
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = target_reg
    dut.rs2_addr.value = target_reg
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Apply asynchronous reset and release reset
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Support precondition: populate the target non-zero register with a known value
    dut.we.value = 1
    dut.rd_addr.value = target_reg
    dut.rd_data.value = stored_val
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pre_rs1 = int(dut.rs1_data.value)
    pre_rs2 = int(dut.rs2_data.value)
    assert pre_rs1 == stored_val, (
        f"Precondition failed on rs1_data for reg 0x{target_reg:02X}: "
        f"expected 0x{stored_val:08X}, got 0x{pre_rs1:08X}"
    )
    assert pre_rs2 == stored_val, (
        f"Precondition failed on rs2_data for reg 0x{target_reg:02X}: "
        f"expected 0x{stored_val:08X}, got 0x{pre_rs2:08X}"
    )

    # Focal stimulus: target the same register with distinct write data while we = 0
    dut.we.value = 0
    dut.rd_addr.value = target_reg
    dut.rd_data.value = candidate_val
    dut.rs1_addr.value = target_reg
    dut.rs2_addr.value = target_reg
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    obs_rs1 = int(dut.rs1_data.value)
    obs_rs2 = int(dut.rs2_data.value)
    assert obs_rs1 == stored_val, (
        f"Expected rs1_data=0x{stored_val:08X} for reg 0x{target_reg:02X} after "
        f"write-disabled cycle with rd_data=0x{candidate_val:08X}, got 0x{obs_rs1:08X}"
    )
    assert obs_rs2 == stored_val, (
        f"Expected rs2_data=0x{stored_val:08X} for reg 0x{target_reg:02X} after "
        f"write-disabled cycle with rd_data=0x{candidate_val:08X}, got 0x{obs_rs2:08X}"
    )

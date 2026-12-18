import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_x0_read_hardwire_in_normal_operation(dut):
    # Drive every declared input port to a known value before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # Reach normal operation: assert then deassert the asynchronous reset.
    # This is only a precondition; reset forcing is NOT used as evidence below.
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support path (precondition only): commit a known nonzero value into
    # register 5 through the synchronous write-commit path.
    dut.rd_addr.value = 0x05
    dut.rd_write.value = 1
    dut.rd_data.value = 0xFFFFFFFF
    await Timer(1, unit="ns")

    # A single rising edge commits rd_data into register 5 (rst = '0').
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Focal observation A: both read ports select register 0.
    # Register-file state is unchanged and NO clock edge is applied here.
    dut.rd_write.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data = 0x00000000 reading address 0 in normal operation, "
        "observed 0x{:08X}".format(int(dut.rs1_data.value))
    )
    assert int(dut.rs2_data.value) == 0x00000000, (
        "expected rs2_data = 0x00000000 reading address 0 in normal operation, "
        "observed 0x{:08X}".format(int(dut.rs2_data.value))
    )

    # Focal observation B: both read ports select the previously written
    # register 5. Identical register-file state; only the address field
    # differs, and still NO clock edge intervenes between A and B.
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x05
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0xFFFFFFFF, (
        "expected rs1_data = 0xFFFFFFFF reading address 5, "
        "observed 0x{:08X}".format(int(dut.rs1_data.value))
    )
    assert int(dut.rs2_data.value) == 0xFFFFFFFF, (
        "expected rs2_data = 0xFFFFFFFF reading address 5, "
        "observed 0x{:08X}".format(int(dut.rs2_data.value))
    )

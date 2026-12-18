import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_x0_hardwired_zero(dut):
    """Verify register x0 always reads zero and ignores writes without disturbing a witness register."""
    rep_addr = 0x05
    rep_value = 0x13579BDF
    x0_write_patterns = (0xFFFFFFFF, 0x80000000, 0x00000001, 0xA5A5A5A5)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Populate one representative non-zero register for isolation checking
    dut.we.value = 1
    dut.rd_addr.value = rep_addr
    dut.rd_data.value = rep_value
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Confirm representative register is stored before x0 write stimulus
    dut.we.value = 0
    dut.rs1_addr.value = rep_addr
    dut.rs2_addr.value = 0x00
    await Timer(1, unit="ns")

    rs1_obs = int(dut.rs1_data.value)
    rs2_obs = int(dut.rs2_data.value)
    assert rs1_obs == rep_value, (
        f"Expected representative register 0x{rep_addr:02X} to hold 0x{rep_value:08X}, "
        f"got 0x{rs1_obs:08X}"
    )
    assert rs2_obs == 0x00000000, (
        f"Expected register 0x00 on rs2_data to read 0x00000000, got 0x{rs2_obs:08X}"
    )

    # Attempt write-enabled transactions to register 0x00 with distinct non-zero patterns
    for pattern in x0_write_patterns:
        dut.we.value = 1
        dut.rd_addr.value = 0x00
        dut.rd_data.value = pattern
        dut.rs1_addr.value = 0x00
        dut.rs2_addr.value = 0x00
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        rs1_obs = int(dut.rs1_data.value)
        rs2_obs = int(dut.rs2_data.value)
        assert rs1_obs == 0x00000000, (
            f"Expected rs1_data=0x00000000 for register 0x00 after writing 0x{pattern:08X}, "
            f"got 0x{rs1_obs:08X}"
        )
        assert rs2_obs == 0x00000000, (
            f"Expected rs2_data=0x00000000 for register 0x00 after writing 0x{pattern:08X}, "
            f"got 0x{rs2_obs:08X}"
        )

    # Verify both read ports for x0 and confirm representative register retained its value
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = rep_addr
    await Timer(1, unit="ns")

    rs1_obs = int(dut.rs1_data.value)
    rs2_obs = int(dut.rs2_data.value)
    assert rs1_obs == 0x00000000, (
        f"Expected rs1_data=0x00000000 for register 0x00, got 0x{rs1_obs:08X}"
    )
    assert rs2_obs == rep_value, (
        f"Expected rs2_data=0x{rep_value:08X} for register 0x{rep_addr:02X}, "
        f"got 0x{rs2_obs:08X}"
    )

    dut.rs1_addr.value = rep_addr
    dut.rs2_addr.value = 0x00
    await Timer(1, unit="ns")

    rs1_obs = int(dut.rs1_data.value)
    rs2_obs = int(dut.rs2_data.value)
    assert rs1_obs == rep_value, (
        f"Expected rs1_data=0x{rep_value:08X} for register 0x{rep_addr:02X}, "
        f"got 0x{rs1_obs:08X}"
    )
    assert rs2_obs == 0x00000000, (
        f"Expected rs2_data=0x00000000 for register 0x00, got 0x{rs2_obs:08X}"
    )

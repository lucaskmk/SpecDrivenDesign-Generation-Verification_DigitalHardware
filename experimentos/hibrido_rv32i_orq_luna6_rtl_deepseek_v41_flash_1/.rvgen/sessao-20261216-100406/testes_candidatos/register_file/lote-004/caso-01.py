import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_disabled_write_preserves_initialized_register(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x0
    dut.rs2_addr.value = 0x0
    dut.rd_addr.value = 0x7
    dut.rd_data.value = 0x13579BDF
    dut.rd_write.value = 0

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Initialize a nonzero register with an enabled write.
    dut.rd_data.value = 0xA5C3697E
    dut.rd_write.value = 1
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    dut.rs1_addr.value = 0x7
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0xA5C3697E, (
        f"Expected initialized x7=0xA5C3697E, observed 0x{observed:08X}"
    )

    # Attempt to change x7 with write enable low; read it back afterward.
    dut.rs1_addr.value = 0x0
    dut.rd_data.value = 0x5A3C9681
    dut.rd_write.value = 0
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    dut.rs1_addr.value = 0x7
    await Timer(1, unit="ns")
    observed = int(dut.rs1_data.value)
    assert observed == 0xA5C3697E, (
        f"Expected x7 to remain 0xA5C3697E with rd_write low, "
        f"observed 0x{observed:08X}"
    )

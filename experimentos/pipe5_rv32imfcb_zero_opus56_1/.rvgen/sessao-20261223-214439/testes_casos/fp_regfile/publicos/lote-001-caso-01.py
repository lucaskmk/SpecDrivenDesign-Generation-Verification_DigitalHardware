import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_suppresses_bypass(dut):
    """Active reset overrides a live f0 bypass and forces all read ports to zero."""
    write_value = 0xA5C3F00F

    # Initialize independently: all inputs known, reset active, write disabled.
    # clk is held low for the whole test, so no write can commit.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.fs1_addr.value = 0x00
    dut.fs2_addr.value = 0x00
    dut.fs3_addr.value = 0x00
    dut.fd_addr.value = 0x00
    dut.fd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Release reset away from any clock edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Set up a bypass from f0 whose condition matches on all three read ports.
    dut.fd_data.value = write_value
    dut.we.value = 1
    await Timer(1, unit="ns")

    # Support only: the bypass is live before reset is activated.
    observed = dut.fs1_data.value
    assert observed == write_value, (
        f"support: bypass on fs1_data with rst=0: "
        f"expected 0x{write_value:08X}, observed {observed}"
    )

    # Reset is the only input that changes; the bypass condition still holds.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    read_ports = (
        ("fs1_data", dut.fs1_data),
        ("fs2_data", dut.fs2_data),
        ("fs3_data", dut.fs3_data),
    )
    for name, port in read_ports:
        observed = port.value
        assert observed == 0x00000000, (
            f"{name} at address 0x00 with rst=1, we=1, "
            f"fd_data=0x{write_value:08X}: "
            f"expected 0x00000000, observed {observed}"
        )

import cocotb
from cocotb.triggers import Timer


def check_read_ports(dut, expected, address, phase):
    """Compare all three read ports with the same expected 32-bit value."""
    for port_name, port in (
        ("fs1_data", dut.fs1_data),
        ("fs2_data", dut.fs2_data),
        ("fs3_data", dut.fs3_data),
    ):
        observed = port.value
        assert observed == expected, (
            f"{phase}: {port_name} at address 0x{address:02X}: "
            f"expected 0x{expected:08X}, observed {observed}"
        )


@cocotb.test()
async def test_we_deassert_removes_bypass(dut):
    """Deasserting only we before any rising edge exposes the stored value."""
    address = 0x0A
    bypass_value = 0xA50A0A0A
    stored_value = 0x00000000

    # Drive every input to a known value. clk stays low for the whole test,
    # so no write can commit.
    dut.clk.value = 0
    dut.we.value = 0
    dut.fs1_addr.value = address
    dut.fs2_addr.value = address
    dut.fs3_addr.value = address
    dut.fd_addr.value = address
    dut.fd_data.value = bypass_value

    # Support: asynchronous reset establishes a known zero stored value.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: confirm that the bypass is live on every matching port.
    dut.we.value = 1
    await Timer(1, unit="ns")
    check_read_ports(dut, bypass_value, address, "support, bypass with we=1")

    # Focal step: we is the only input that changes. The addresses still match,
    # fd_data is still nonzero, rst is inactive and clk is still low.
    dut.we.value = 0
    await Timer(1, unit="ns")
    check_read_ports(
        dut, stored_value, address, "focal, matching address with we=0"
    )

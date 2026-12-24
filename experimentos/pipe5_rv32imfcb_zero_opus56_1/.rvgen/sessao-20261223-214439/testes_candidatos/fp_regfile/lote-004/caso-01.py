import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_rising_edge_commits_enabled_write_to_f0(dut):
    """An enabled write to f0 is stored by a single rising clock edge."""
    address = 0x00
    write_value = 0xA5C37E19

    def check_all_ports(expected, phase):
        for name, port in (
            ("fs1_data", dut.fs1_data),
            ("fs2_data", dut.fs2_data),
            ("fs3_data", dut.fs3_data),
        ):
            observed = port.value
            assert observed == expected, (
                f"{phase}: {name} at address 0x{address:02X}: "
                f"expected 0x{expected:08X}, observed {observed}"
            )

    # Drive every input to a known value with reset active and clk low.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.fs1_addr.value = address
    dut.fs2_addr.value = address
    dut.fs3_addr.value = address
    dut.fd_addr.value = address
    dut.fd_data.value = 0x00000000
    await Timer(5, unit="ns")

    # Release reset away from any clock edge.
    dut.rst.value = 0
    await Timer(5, unit="ns")

    # Support: the stored value of f0 is zero before the commit.
    check_all_ports(0x00000000, "before write, we=0")

    # Present the write while clk is low, well before the rising edge.
    dut.fd_data.value = write_value
    dut.we.value = 1
    await Timer(5, unit="ns")

    # Single committing edge, with write inputs and reset held stable.
    dut.clk.value = 1
    await Timer(5, unit="ns")

    # Remove the bypass while clk is still high, so no falling edge has
    # occurred and the outputs can come only from stored state.
    dut.we.value = 0
    await Timer(1, unit="ns")

    # Witness: the value presented at the rising edge was stored.
    check_all_ports(write_value, "after rising edge, we=0")

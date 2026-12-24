import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_we_active_address_mismatch_returns_stored_value(dut):
    """With we=1 and rst=0, ports not addressing fd_addr return stored data."""
    read_addr = 0x0A
    other_addr = 0x15  # Not addressed by any read port.
    write_data = 0xA5C3965A
    stored_value = 0x00000000

    def check_ports(phase, fd_addr, expected):
        for name in ("fs1_data", "fs2_data", "fs3_data"):
            observed = getattr(dut, name).value
            assert observed == expected, (
                f"{phase}: {name} with read address 0x{read_addr:02X}, "
                f"fd_addr 0x{fd_addr:02X}, we=1, rst=0: "
                f"expected 0x{expected:08X}, observed {observed}"
            )

    # Drive every input and apply the asynchronous reset. The clock stays low
    # for the whole test, so no write can ever commit.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.fs1_addr.value = read_addr
    dut.fs2_addr.value = read_addr
    dut.fs3_addr.value = read_addr
    dut.fd_addr.value = read_addr
    dut.fd_data.value = write_data
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: matching addresses prove the write data is live on all ports.
    dut.we.value = 1
    await Timer(1, unit="ns")
    check_ports("support (matching address)", read_addr, write_data)

    # Focal step: change only the destination address.
    dut.fd_addr.value = other_addr
    await Timer(1, unit="ns")
    check_ports("focal (address mismatch)", other_addr, stored_value)

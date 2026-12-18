import cocotb
from cocotb.triggers import Timer


def _hex32(value):
    return f"0x{value:08X}"


async def _check_ports(dut, rs1_addr, rs2_addr, exp1, exp2, label):
    """Drive both read addresses, wait briefly, and compare both read ports."""
    dut.rs1_addr.value = rs1_addr
    dut.rs2_addr.value = rs2_addr
    await Timer(1, unit="ns")
    got1 = int(dut.rs1_data.value)
    got2 = int(dut.rs2_data.value)
    assert got1 == exp1, (
        f"{label}: rs1_data with rs1_addr=0x{rs1_addr:X}: "
        f"expected {_hex32(exp1)}, observed {_hex32(got1)}"
    )
    assert got2 == exp2, (
        f"{label}: rs2_data with rs2_addr=0x{rs2_addr:X}: "
        f"expected {_hex32(exp2)}, observed {_hex32(got2)}"
    )


@cocotb.test()
async def test_reg_file_x0_write_ignored(dut):
    """A committed write to x0 with nonzero data changes nothing; x0, x1, x31 read zero."""
    # Support: drive every input to a known value with clk low, then reset asynchronously.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_we.value = 0
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Pre-edge: x0 reads zero on both ports.
    await _check_ports(dut, 0x00, 0x00, 0x00000000, 0x00000000, "pre-edge x0")

    # Focal: write-enabled, rd_addr = x0, nonzero full-width data, one rising edge.
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xFFFFFFFF
    dut.rd_we.value = 1
    await Timer(1, unit="ns")

    # Pre-edge: still zero with the write staged (no bypass).
    await _check_ports(dut, 0x00, 0x00, 0x00000000, 0x00000000, "staged x0")

    dut.clk.value = 1
    await Timer(1, unit="ns")
    await _check_ports(dut, 0x00, 0x00, 0x00000000, 0x00000000, "after rising edge x0")

    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Post-edge observations: x0, x1 and x31 on both ports (same address on both).
    await _check_ports(dut, 0x00, 0x00, 0x00000000, 0x00000000, "post-edge x0")
    await _check_ports(dut, 0x01, 0x01, 0x00000000, 0x00000000, "post-edge x1")
    await _check_ports(dut, 0x1F, 0x1F, 0x00000000, 0x00000000, "post-edge x31")

    # Mixed addresses: confirm zero is per-port and ports are not crossed.
    await _check_ports(dut, 0x00, 0x1F, 0x00000000, 0x00000000, "post-edge x0/x31")
    await _check_ports(dut, 0x01, 0x00, 0x00000000, 0x00000000, "post-edge x1/x0")

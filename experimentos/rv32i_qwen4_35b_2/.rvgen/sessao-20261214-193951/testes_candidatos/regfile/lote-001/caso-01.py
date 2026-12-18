import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_release_leaves_all_zero_state(dut):
    """After asynchronous reset release with no write committed, every
    architectural register reads as 0x00000000 through both asynchronous
    read ports, which remain fully driven in normal operation."""

    # Drive every input port to a known value before the first observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # Support prefix (already covered by TC-11): while rst is asserted and
    # the clock is idle, both read ports are forced to 0x00000000.
    # This interval is reused as a prefix and is not counted as new evidence.
    await Timer(1, unit="ns")
    rs1 = int(dut.rs1_data.value)
    rs2 = int(dut.rs2_data.value)
    assert (rs1, rs2) == (0x00000000, 0x00000000), (
        "expected rs1_data=0x00000000 and rs2_data=0x00000000 during reset "
        "assertion, observed rs1_data=0x%08X and rs2_data=0x%08X" % (rs1, rs2)
    )

    # New evidence begins here: release reset (rst -> 0).
    # rd_write stays inactive; rd_data carries a defined value but is
    # unobserved. The clock remains quiescent with no rising edges.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Representative address subset: zero register (0x00), one low non-zero
    # index (0x01), and the highest index (0x1F). Both read ports are
    # selected to each address. Reads are asynchronous: each selection is
    # allowed to settle before observation, without advancing clk.
    for addr in (0x00, 0x01, 0x1F):
        dut.rs1_addr.value = addr
        dut.rs2_addr.value = addr
        await Timer(1, unit="ns")

        rs1 = int(dut.rs1_data.value)
        rs2 = int(dut.rs2_data.value)

        assert rs1 == 0x00000000, (
            "expected rs1_data=0x00000000 for addr=0x%02X after reset "
            "release, observed rs1_data=0x%08X" % (addr, rs1)
        )
        assert rs2 == 0x00000000, (
            "expected rs2_data=0x00000000 for addr=0x%02X after reset "
            "release, observed rs2_data=0x%08X" % (addr, rs2)
        )

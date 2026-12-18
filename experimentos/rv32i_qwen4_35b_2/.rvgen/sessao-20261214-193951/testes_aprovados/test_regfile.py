import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_read_ports_to_zero(dut):
    """rst='1' drives both asynchronous read ports to 0x00000000."""
    # Drive every input port to a known value before the first observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x05
    dut.rs2_addr.value = 0x0A
    dut.rd_addr.value = 0x03
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # rst is asynchronous and level-sensitive: no clock edge is needed.
    await Timer(1, unit="ns")

    rs1 = int(dut.rs1_data.value)
    rs2 = int(dut.rs2_data.value)
    assert (rs1, rs2) == (0x00000000, 0x00000000), (
        "expected rs1_data=0x00000000 and rs2_data=0x00000000 while rst=1, "
        "observed rs1_data=0x%08X and rs2_data=0x%08X" % (rs1, rs2)
    )

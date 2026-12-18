import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_x0_reads_zero(dut):
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = 0x00   # select x0
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xFFFFFFFF
    dut.rd_write.value = 0

    # Read ports are asynchronous: settle without a clock edge.
    await Timer(1, unit="ns")

    # x0 must always read back as zero on the rs1 port, independent of
    # reset history or write-port activity.
    assert int(dut.rs1_data.value) == 0x00000000, (
        f"expected rs1_data 0x00000000 for x0, observed {int(dut.rs1_data.value):08X}"
    )

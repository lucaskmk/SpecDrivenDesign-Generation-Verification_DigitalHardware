import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_x0_write_suppression(dut):
    # Focal causal behavior: a clocked write transaction whose destination is
    # x0, presented with rd_write asserted and rst deasserted, is suppressed.
    # x0 must keep presenting all-zero on the asynchronous read ports.
    #
    # Initialization only drives known input values; no reset assertion is used
    # here because x0 is specified to read zero independently of reset history.
    dut.clk.value = 0
    dut.rst.value = 0               # deasserted; not asserted in this case
    dut.rs1_addr.value = 0x00       # x0
    dut.rs2_addr.value = 0x00       # x0
    dut.rd_addr.value = 0x00        # write destination selects x0
    dut.rd_data.value = 0xDEADBEEF  # nonzero pattern on the write data input
    dut.rd_write.value = 1          # write enabled

    # Let the single store transaction settle before any clock edge.
    await Timer(1, unit="ns")

    # Exactly one rising clock edge occurs while the transaction is stable.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Point the read ports at x0 and let the asynchronous outputs settle.
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    await Timer(1, unit="ns")

    # The asserted write aimed at x0 produced no change: x0 still reads zero.
    assert int(dut.rs1_data.value) == 0x00000000, (
        f"expected rs1_data 0x00000000 for x0 after a suppressed write, "
        f"observed {int(dut.rs1_data.value):08X}"
    )
    assert int(dut.rs2_data.value) == 0x00000000, (
        f"expected rs2_data 0x00000000 for x0 after a suppressed write, "
        f"observed {int(dut.rs2_data.value):08X}"
    )

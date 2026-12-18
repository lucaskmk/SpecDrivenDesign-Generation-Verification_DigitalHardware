import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

@cocotb.test()
async def test_regfile_diagnostico_01(dut):
    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    # Initialize every declared input to a known level.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    await Timer(1, unit="ns")

    # Deassert the asynchronous reset; no clock edge is required.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # First commit: write V(7) = 0x07070707 into x7.
    dut.rd_addr.value = 0x07
    dut.rd_data.value = 0x07070707
    dut.rd_write.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Observe x7 before the second commit (proves the read path works).
    dut.rs1_addr.value = 0x07
    await Timer(1, unit="ns")
    val_before = int(dut.rs1_data.value)

    # Second commit: the contract-valid edge that previously failed.
    dut.rd_data.value = 0xDEADBEEF
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Observe x7 after the second commit.
    val_after = int(dut.rs1_data.value)

    assert (val_before == 0x07070707) and (val_after == 0xDEADBEEF), \
        f"expected x7=0x07070707 then 0xDEADBEEF, got pre={val_before:#010x} post={val_after:#010x}"

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_write_path_diagnostico(dut):
    """Minimal diagnostic: commit rd_data to a non-zero register and read it back.

    Targets the write path (rd_data -> register -> rs1_data) that the earlier
    failure evidence identified as defective.  If the DUT stores 0 instead of
    the driven rd_data, this assertion will expose it immediately.
    """

    # ---- start the single clock for the DUT ----
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # ---- initialise every input port to a known value ----
    dut.rst.value = 1          # async reset asserted
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0

    # let the asynchronous reset settle (no clock edge required)
    await Timer(2, unit="ns")

    # ---- deassert reset ----
    dut.rst.value = 0
    await Timer(2, unit="ns")

    # ---- drive a write to x7 with a distinctive value ----
    dut.rd_addr.value = 0x07
    dut.rd_data.value = 0xDEADBEEF
    dut.rd_write.value = 1

    # ---- wait for the next rising edge to commit the write ----
    await RisingEdge(dut.clk)
    await Timer(2, unit="ns")          # allow sequential logic to settle

    # ---- disable write, point rs1 at x7, and read back ----
    dut.rd_write.value = 0
    dut.rs1_addr.value = 0x07
    await Timer(2, unit="ns")          # async read ports need settling time

    # ---- single focused assertion ----
    expected = 0xDEADBEEF
    observed = int(dut.rs1_data.value)
    assert observed == expected, (
        f"Write-path failure: expected x7=0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )

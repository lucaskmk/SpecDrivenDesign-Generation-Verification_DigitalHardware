import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


WRITE_INDEX = 0x0D          # representative non-zero, non-boundary register (x13)
UNWRITTEN_INDEX = 0x16      # different non-zero register that is never written (x22)
STORED_WORD = 0xC3A55A1E    # distinctive word, all four bytes different
DECOY_WORD = 0x1F2E3D4C     # different word driven on wdata after the commit


@cocotb.test()
async def test_regfile_write_commit_persists_with_we_low(dut):
    """A write requested with we=1 is stored at one rising edge and read back from storage with we=0."""
    # Drive every input to a known value before anything else.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x00
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000

    # Support: asynchronous reset pulse establishes the all-zero baseline.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Align to a rising edge with no write requested, then set up the write
    # well away from the committing edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    dut.raddr1.value = WRITE_INDEX
    dut.raddr2.value = UNWRITTEN_INDEX
    dut.waddr.value = WRITE_INDEX
    dut.wdata.value = STORED_WORD
    dut.we.value = 1

    # Focal: hold the request across exactly one rising clock edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Deassert write enable and change the write data, keeping the write address.
    dut.we.value = 0
    dut.wdata.value = DECOY_WORD
    await Timer(1, unit="ns")

    observed1 = int(dut.rdata1.value)
    observed2 = int(dut.rdata2.value)
    assert observed1 == STORED_WORD, (
        f"storage read on port 1 after commit with we=0: expected rdata1=0x{STORED_WORD:08X}, "
        f"observed 0x{observed1:08X}"
    )
    assert observed1 != DECOY_WORD, (
        f"rdata1 must not follow changed wdata with we=0: expected 0x{STORED_WORD:08X}, "
        f"observed 0x{observed1:08X}"
    )
    assert observed2 == 0x00000000, (
        f"unwritten register on port 2: expected rdata2=0x00000000, observed 0x{observed2:08X}"
    )

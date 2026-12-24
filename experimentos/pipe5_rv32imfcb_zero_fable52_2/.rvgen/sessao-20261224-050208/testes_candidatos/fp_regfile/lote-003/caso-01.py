import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

STORED_F0_WORD = 0xA55A3CC3      # distinctive non-zero word committed to f0
PENDING_WDATA = 0x5AA5C33C       # non-zero, differs from the stored f0 word
READ_ADDR_PORT1 = 0x00           # port 1 stays on f0
READ_ADDR_PORT2 = 0x01           # fixed, differs from the write address
READ_ADDR_PORT3 = 0x02           # fixed, differs from the write address
NON_MATCHING_WADDR = 0x10        # differs from address 0x00 in exactly one bit


def _is_resolved(value):
    """True when every bit of the sampled value is a plain 0 or 1."""
    text = str(value)
    return len(text) > 0 and all(ch in "01" for ch in text)


@cocotb.test()
async def test_fp_regfile_no_bypass_on_non_matching_waddr(dut):
    """we = 1 with waddr /= raddr1: rdata1 shows the stored f0 word, not wdata."""
    # Drive every input to a known binary value before anything else.
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = READ_ADDR_PORT1
    dut.raddr2.value = READ_ADDR_PORT2
    dut.raddr3.value = READ_ADDR_PORT3

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: asynchronous reset pulse to reach a known state.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Support: commit one distinctive word to f0 with a single rising edge.
    await FallingEdge(dut.clk)
    dut.we.value = 1
    dut.waddr.value = 0x00
    dut.wdata.value = STORED_F0_WORD & 0xFFFFFFFF
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.we.value = 0
    dut.wdata.value = 0x00000000
    await Timer(1, unit="ns")

    precondition_value = dut.rdata1.value
    assert _is_resolved(precondition_value), (
        f"precondition: rdata1 must be resolved after the f0 write, "
        f"expected 0x{STORED_F0_WORD:08X}, observed {precondition_value}"
    )
    precondition = int(precondition_value)
    assert precondition == STORED_F0_WORD, (
        f"precondition: f0 stored word expected 0x{STORED_F0_WORD:08X}, "
        f"observed 0x{precondition:08X}"
    )

    # Focal: enabled write to a non-matching address, well before the next
    # rising edge (2 ns after the last one, with a 10 ns period).
    dut.raddr1.value = READ_ADDR_PORT1
    dut.waddr.value = NON_MATCHING_WADDR
    dut.wdata.value = PENDING_WDATA & 0xFFFFFFFF
    dut.we.value = 1
    await Timer(1, unit="ns")

    focal_value = dut.rdata1.value
    assert _is_resolved(focal_value), (
        f"rdata1 must be fully resolved with we=1 and non-matching waddr, "
        f"expected 0x{STORED_F0_WORD:08X}, observed {focal_value}"
    )
    observed = int(focal_value)

    # Withdraw the pending write before any rising edge can commit it.
    dut.we.value = 0
    await Timer(1, unit="ns")

    assert observed == STORED_F0_WORD, (
        f"rdata1 with raddr1=0x00, we=1, waddr=0x{NON_MATCHING_WADDR:02X}: "
        f"expected stored f0 word 0x{STORED_F0_WORD:08X}, "
        f"observed 0x{observed:08X}"
    )
    assert observed != PENDING_WDATA, (
        f"rdata1 must not show wdata on a non-matching address: "
        f"expected 0x{STORED_F0_WORD:08X}, observed 0x{observed:08X} "
        f"(equal to wdata 0x{PENDING_WDATA:08X})"
    )
    assert observed != 0x00000000, (
        f"rdata1 must not be zero: expected 0x{STORED_F0_WORD:08X}, "
        f"observed 0x{observed:08X}"
    )

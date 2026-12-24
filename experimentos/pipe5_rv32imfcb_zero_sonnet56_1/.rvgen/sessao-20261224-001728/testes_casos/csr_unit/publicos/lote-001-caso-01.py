import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def mscratch_rw_write_is_stored_on_rising_edge(dut):
    """A legal RW write to mscratch is visible only after the rising edge."""
    mscratch = 0x340
    reset_value = 0x00000000
    write_data = 0xA5C3F01E

    def read_rdata():
        return int(dut.csr_rdata.value)

    # Drive every input to a known, inactive state with reset asserted.
    dut.rst.value = 1
    dut.csr_valid.value = 0
    dut.csr_op.value = 0x0
    dut.csr_addr.value = mscratch
    dut.csr_wdata.value = 0x00000000
    dut.csr_src_nonzero.value = 0
    dut.trap_take.value = 0
    dut.trap_cause.value = 0x0
    dut.trap_pc.value = 0x00000000
    dut.trap_tval.value = 0x00000000
    dut.mret_take.value = 0
    dut.fflags_we.value = 0
    dut.fflags_in.value = 0x00
    dut.fp_dirty.value = 0
    dut.retire.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset across a rising edge, then release it while clk is low.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Present one RW access to mscratch while clk is low.
    await FallingEdge(dut.clk)
    dut.csr_valid.value = 1
    dut.csr_op.value = 0x1
    dut.csr_addr.value = mscratch
    dut.csr_wdata.value = write_data
    dut.csr_src_nonzero.value = 1
    await Timer(1, unit="ns")

    observed = read_rdata()
    assert observed == reset_value, (
        "mscratch before the committing edge: "
        f"expected 0x{reset_value:08X}, observed 0x{observed:08X}"
    )
    illegal = int(dut.csr_illegal.value)
    assert illegal == 0, (
        f"csr_illegal during a legal mscratch write: expected 0, observed {illegal}"
    )

    # Exactly one rising edge sees the access.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.csr_valid.value = 0
    dut.csr_op.value = 0x0
    dut.csr_wdata.value = 0x00000000
    dut.csr_src_nonzero.value = 0
    await Timer(1, unit="ns")

    observed = read_rdata()
    assert observed == write_data, (
        "mscratch after the committing edge: "
        f"expected 0x{write_data:08X}, observed 0x{observed:08X}"
    )

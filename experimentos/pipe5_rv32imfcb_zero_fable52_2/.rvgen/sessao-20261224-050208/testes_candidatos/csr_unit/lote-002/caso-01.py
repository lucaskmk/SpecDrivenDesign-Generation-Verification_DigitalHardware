import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge, Timer

CSR_MSCRATCH = 0x340
CSR_OP_WRITE = 0x1  # CSRRW class (funct3 = 001)
WRITE_VALUE = 0xA5C3_17E9  # distinctive, mixed bit patterns in all four bytes
RESET_VALUE = 0x00000000


def drive_idle(dut):
    """Drive every non-clock input to an idle (bubble) value."""
    dut.valid.value = 0
    dut.pc.value = 0x00000000
    dut.exc_valid.value = 0
    dut.exc_cause.value = 0x00
    dut.exc_tval.value = 0x00000000
    dut.mret.value = 0
    dut.csr_en.value = 0
    dut.csr_op.value = 0x0
    dut.csr_addr.value = CSR_MSCRATCH
    dut.csr_wdata.value = 0x00000000
    dut.csr_src_zero.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x00
    dut.fp_dirty.value = 0


@cocotb.test()
async def test_mscratch_write_class_commit(dut):
    """A valid CSRRW-class commit slot on mscratch shows the old value on
    csr_rdata during the slot and stores the written value at the rising edge."""
    # Known inputs with asynchronous reset asserted before the clock starts.
    dut.rst.value = 1
    drive_idle(dut)

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset for a while, then release it away from a rising edge.
    await Timer(3, unit="ns")
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    drive_idle(dut)

    # Let one idle (bubble) slot pass after reset release.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)

    # Present exactly one valid write-class commit slot on mscratch.
    dut.valid.value = 1
    dut.pc.value = 0x00000100
    dut.exc_valid.value = 0
    dut.mret.value = 0
    dut.csr_en.value = 1
    dut.csr_op.value = CSR_OP_WRITE
    dut.csr_addr.value = CSR_MSCRATCH
    dut.csr_wdata.value = WRITE_VALUE
    dut.csr_src_zero.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x00
    dut.fp_dirty.value = 0

    # Sample combinational outputs during the slot, before the rising edge.
    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    assert observed == RESET_VALUE, (
        f"write slot csr_rdata (old mscratch): expected 0x{RESET_VALUE:08X}, "
        f"observed 0x{observed:08X}"
    )
    assert observed != WRITE_VALUE, (
        f"write slot csr_rdata must not show the pending write value "
        f"0x{WRITE_VALUE:08X}, observed 0x{observed:08X}"
    )
    trap = int(dut.trap_taken.value)
    assert trap == 0, f"write slot trap_taken: expected 0, observed {trap}"
    redir = int(dut.redirect.value)
    assert redir == 0, f"write slot redirect: expected 0, observed {redir}"

    # Commit edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Bubble probe slot addressing mscratch (no side effects on mscratch).
    drive_idle(dut)
    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    assert observed == WRITE_VALUE, (
        f"probe slot csr_rdata (mscratch after commit): expected "
        f"0x{WRITE_VALUE:08X}, observed 0x{observed:08X}"
    )
    trap = int(dut.trap_taken.value)
    assert trap == 0, f"probe slot trap_taken: expected 0, observed {trap}"
    redir = int(dut.redirect.value)
    assert redir == 0, f"probe slot redirect: expected 0, observed {redir}"

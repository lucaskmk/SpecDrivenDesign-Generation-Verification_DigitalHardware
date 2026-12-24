import cocotb
from cocotb.triggers import Timer


CSR_MSTATUS = 0x300
CSR_MSCRATCH = 0x340

MSTATUS_RESET_VALUE = 0x00003800  # MPP = both ones (bits 12:11), FS = Initial (bit 13)


async def settle():
    """Let combinational logic settle without any clock edge."""
    await Timer(1, unit="ns")


@cocotb.test()
async def test_async_reset_state_without_clock_edge(dut):
    """Asynchronous reset: with rst high and no rising clock edge, outputs reflect the reset state."""
    # Drive every input to a known idle value; the clock is held low for the whole test.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.valid.value = 0
    dut.pc.value = 0x00000000
    dut.exc_valid.value = 0
    dut.exc_cause.value = 0x00
    dut.exc_tval.value = 0x00000000
    dut.mret.value = 0
    dut.csr_en.value = 0
    dut.csr_op.value = 0x0
    dut.csr_addr.value = CSR_MSTATUS
    dut.csr_wdata.value = 0x00000000
    dut.csr_src_zero.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x00
    dut.fp_dirty.value = 0
    await settle()

    # Assert the asynchronous reset; no clock edge is ever applied.
    dut.rst.value = 1
    await settle()

    assert int(dut.clk.value) == 0, (
        f"clk must stay low for this test: expected 0, observed {int(dut.clk.value)}"
    )

    # Probe mstatus (bubble slot, csr_en low): side-effect-free combinational read.
    dut.csr_addr.value = CSR_MSTATUS
    await settle()

    mstatus = int(dut.csr_rdata.value)
    assert mstatus == MSTATUS_RESET_VALUE, (
        f"mstatus under reset: expected 0x{MSTATUS_RESET_VALUE:08X}, observed 0x{mstatus:08X}"
    )

    frm = int(dut.frm.value)
    assert frm == 0x0, f"frm under reset: expected 0x0, observed 0x{frm:X}"

    fs_off = int(dut.fs_off.value)
    assert fs_off == 0, f"fs_off under reset: expected 0, observed {fs_off}"

    trap_taken = int(dut.trap_taken.value)
    assert trap_taken == 0, (
        f"trap_taken under reset with bubble slot: expected 0, observed {trap_taken}"
    )

    redirect = int(dut.redirect.value)
    assert redirect == 0, (
        f"redirect under reset with bubble slot: expected 0, observed {redirect}"
    )

    redirect_pc = int(dut.redirect_pc.value)
    assert redirect_pc == 0x00000000, (
        f"redirect_pc under reset: expected 0x00000000, observed 0x{redirect_pc:08X}"
    )

    # Probe one stored full-width CSR (mscratch), still under reset and without a clock edge.
    dut.csr_addr.value = CSR_MSCRATCH
    await settle()

    mscratch = int(dut.csr_rdata.value)
    assert mscratch == 0x00000000, (
        f"mscratch under reset: expected 0x00000000, observed 0x{mscratch:08X}"
    )

    # The exported state outputs must be unaffected by the probe address change.
    frm = int(dut.frm.value)
    assert frm == 0x0, f"frm under reset after probe change: expected 0x0, observed 0x{frm:X}"

    fs_off = int(dut.fs_off.value)
    assert fs_off == 0, (
        f"fs_off under reset after probe change: expected 0, observed {fs_off}"
    )

    trap_taken = int(dut.trap_taken.value)
    assert trap_taken == 0, (
        f"trap_taken under reset after probe change: expected 0, observed {trap_taken}"
    )

    redirect = int(dut.redirect.value)
    assert redirect == 0, (
        f"redirect under reset after probe change: expected 0, observed {redirect}"
    )

    redirect_pc = int(dut.redirect_pc.value)
    assert redirect_pc == 0x00000000, (
        f"redirect_pc under reset after probe change: expected 0x00000000, "
        f"observed 0x{redirect_pc:08X}"
    )

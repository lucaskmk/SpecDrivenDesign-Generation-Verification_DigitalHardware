import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

CSR_MSCRATCH = 0x340

OP_NONE = 0x0
OP_WRITE = 0x1  # CSRRW class
OP_SET = 0x2    # CSRRS class

OLD_VALUE = 0x0F0F3355    # preloaded mscratch value (non-zero, non-all-ones)
SET_WDATA = 0x00FF5A5A    # partially overlaps OLD_VALUE
EXPECTED_OR = OLD_VALUE | SET_WDATA             # 0x0FFF7B5F
CLEAR_RESULT = OLD_VALUE & ~SET_WDATA & 0xFFFFFFFF  # 0x0F002105 (stimulus sanity only)


def drive_idle(dut, csr_addr=CSR_MSCRATCH):
    """Drive a bubble slot: nothing valid, csr_addr used only as a read probe."""
    dut.valid.value = 0
    dut.pc.value = 0x00000000
    dut.exc_valid.value = 0
    dut.exc_cause.value = 0x00
    dut.exc_tval.value = 0x00000000
    dut.mret.value = 0
    dut.csr_en.value = 0
    dut.csr_op.value = OP_NONE
    dut.csr_addr.value = csr_addr
    dut.csr_wdata.value = 0x00000000
    dut.csr_src_zero.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x00
    dut.fp_dirty.value = 0


def drive_csr_commit(dut, op, addr, wdata, pc):
    """Drive a valid, non-trapping CSR commit slot (no exception, no mret, no FP inputs)."""
    dut.valid.value = 1
    dut.pc.value = pc
    dut.exc_valid.value = 0
    dut.exc_cause.value = 0x00
    dut.exc_tval.value = 0x00000000
    dut.mret.value = 0
    dut.csr_en.value = 1
    dut.csr_op.value = op
    dut.csr_addr.value = addr
    dut.csr_wdata.value = wdata
    dut.csr_src_zero.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x00
    dut.fp_dirty.value = 0


@cocotb.test()
async def test_mscratch_set_class_ors_old_value_with_wdata(dut):
    """Set-class CSR op on mscratch: csr_rdata shows the old value, then mscratch = old OR csr_wdata."""
    # Stimulus sanity: the chosen patterns must make OR distinguishable.
    assert SET_WDATA & ~OLD_VALUE & 0xFFFFFFFF != 0, "csr_wdata must set bits clear in old value"
    assert OLD_VALUE & ~SET_WDATA & 0xFFFFFFFF != 0, "old value must have bits clear in csr_wdata"
    assert EXPECTED_OR not in (OLD_VALUE, SET_WDATA, CLEAR_RESULT), "OR result must be distinctive"

    # Known values on every input, asynchronous reset asserted.
    drive_idle(dut)
    dut.rst.value = 1
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(2, unit="ns")
    observed = int(dut.csr_rdata.value)
    assert observed == 0x00000000, (
        f"mscratch during reset: expected 0x00000000, observed 0x{observed:08X}"
    )

    # Release reset away from the rising edge and present the support preload slot.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    drive_csr_commit(dut, OP_WRITE, CSR_MSCRATCH, OLD_VALUE, pc=0x00000100)
    await Timer(1, unit="ns")
    observed = int(dut.trap_taken.value)
    assert observed == 0, f"preload slot trap_taken: expected 0, observed {observed}"

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    drive_idle(dut)

    # Focal slot: set-class operation on mscratch, csr_src_zero low.
    await FallingEdge(dut.clk)
    drive_csr_commit(dut, OP_SET, CSR_MSCRATCH, SET_WDATA, pc=0x00000104)
    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    assert observed == OLD_VALUE, (
        f"focal slot csr_rdata (old mscratch): expected 0x{OLD_VALUE:08X}, "
        f"observed 0x{observed:08X}"
    )
    assert observed != EXPECTED_OR, (
        f"focal slot csr_rdata must not show the pending OR result 0x{EXPECTED_OR:08X}, "
        f"observed 0x{observed:08X}"
    )
    observed_trap = int(dut.trap_taken.value)
    assert observed_trap == 0, f"focal slot trap_taken: expected 0, observed {observed_trap}"
    observed_redirect = int(dut.redirect.value)
    assert observed_redirect == 0, f"focal slot redirect: expected 0, observed {observed_redirect}"

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Bubble probe slot addressing mscratch.
    drive_idle(dut, csr_addr=CSR_MSCRATCH)
    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    assert observed == EXPECTED_OR, (
        f"mscratch after set-class commit: expected 0x{EXPECTED_OR:08X} (old OR csr_wdata), "
        f"observed 0x{observed:08X}"
    )
    assert observed != SET_WDATA, (
        f"mscratch after set-class commit must differ from csr_wdata alone 0x{SET_WDATA:08X} "
        f"(write class applied instead), observed 0x{observed:08X}"
    )

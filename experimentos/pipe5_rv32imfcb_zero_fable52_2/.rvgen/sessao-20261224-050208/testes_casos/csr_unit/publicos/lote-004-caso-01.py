import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

CSR_MSCRATCH = 0x340

OP_NONE = 0x0
OP_WRITE = 0x1   # CSRRW class
OP_CLEAR = 0x3   # CSRRC class

OLD_VALUE = 0x0F0F3355    # mixed preload pattern (neither all zeros nor all ones)
CLEAR_MASK = 0x00FF5A5A   # partially overlaps OLD_VALUE
EXPECTED_CLEARED = OLD_VALUE & ~CLEAR_MASK & 0xFFFFFFFF   # 0x0F002105
EXPECTED_IF_SET = (OLD_VALUE | CLEAR_MASK) & 0xFFFFFFFF   # 0x0FFF7B5F


def drive_idle(dut):
    """Drive every input port to a known bubble (no instruction) value."""
    dut.valid.value = 0
    dut.pc.value = 0x00000000
    dut.exc_valid.value = 0
    dut.exc_cause.value = 0x00
    dut.exc_tval.value = 0x00000000
    dut.mret.value = 0
    dut.csr_en.value = 0
    dut.csr_op.value = OP_NONE
    dut.csr_addr.value = CSR_MSCRATCH
    dut.csr_wdata.value = 0x00000000
    dut.csr_src_zero.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x00
    dut.fp_dirty.value = 0


async def commit_edge(dut):
    """Advance one commit slot and move away from the rising edge."""
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")


@cocotb.test()
async def test_mscratch_clear_class_commit(dut):
    """Clear-class CSR access on mscratch: old value read, old AND NOT wdata stored."""
    # Self-check of the chosen stimulus: mask partially overlaps the old value.
    assert OLD_VALUE & CLEAR_MASK != 0, "stimulus: mask must hit set bits of old value"
    assert CLEAR_MASK & ~OLD_VALUE & 0xFFFFFFFF != 0, "stimulus: mask must hit clear bits"
    assert EXPECTED_CLEARED != 0, "stimulus: old value must keep bits outside the mask"

    # ---- Reset (asynchronous, active high) with all inputs known ----
    drive_idle(dut)
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    await commit_edge(dut)          # hold reset across one rising edge
    dut.rst.value = 0
    await commit_edge(dut)          # one idle bubble slot after release

    # ---- Support slot: preload mscratch through a write-class commit ----
    dut.valid.value = 1
    dut.pc.value = 0x00000100
    dut.csr_en.value = 1
    dut.csr_op.value = OP_WRITE
    dut.csr_addr.value = CSR_MSCRATCH
    dut.csr_wdata.value = OLD_VALUE
    dut.csr_src_zero.value = 0
    await Timer(1, unit="ns")
    trap = int(dut.trap_taken.value)
    assert trap == 0, (
        f"preload slot trap_taken: expected 0, observed {trap}"
    )
    await commit_edge(dut)

    # ---- Focal slot: clear-class access to mscratch, csr_src_zero low ----
    dut.valid.value = 1
    dut.pc.value = 0x00000104
    dut.exc_valid.value = 0
    dut.mret.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x00
    dut.fp_dirty.value = 0
    dut.csr_en.value = 1
    dut.csr_op.value = OP_CLEAR
    dut.csr_addr.value = CSR_MSCRATCH
    dut.csr_wdata.value = CLEAR_MASK
    dut.csr_src_zero.value = 0
    await Timer(1, unit="ns")

    rdata_focal = int(dut.csr_rdata.value)
    assert rdata_focal == OLD_VALUE, (
        f"focal slot csr_rdata (old mscratch): expected 0x{OLD_VALUE:08X}, "
        f"observed 0x{rdata_focal:08X}"
    )
    trap = int(dut.trap_taken.value)
    assert trap == 0, f"focal slot trap_taken: expected 0, observed {trap}"
    redir = int(dut.redirect.value)
    assert redir == 0, f"focal slot redirect: expected 0, observed {redir}"

    await commit_edge(dut)

    # ---- Witness: bubble probe slot reading mscratch ----
    drive_idle(dut)
    dut.csr_addr.value = CSR_MSCRATCH
    await Timer(1, unit="ns")

    probed = int(dut.csr_rdata.value)
    assert probed == EXPECTED_CLEARED, (
        f"mscratch after clear-class commit: expected 0x{EXPECTED_CLEARED:08X} "
        f"(old AND NOT csr_wdata), observed 0x{probed:08X}"
    )
    assert probed != OLD_VALUE, (
        f"mscratch must differ from old value 0x{OLD_VALUE:08X} (no-op behavior), "
        f"observed 0x{probed:08X}"
    )
    assert probed != CLEAR_MASK, (
        f"mscratch must differ from csr_wdata 0x{CLEAR_MASK:08X} (write-class behavior), "
        f"observed 0x{probed:08X}"
    )
    assert probed != EXPECTED_IF_SET, (
        f"mscratch must differ from old OR csr_wdata 0x{EXPECTED_IF_SET:08X} "
        f"(set-class behavior), observed 0x{probed:08X}"
    )

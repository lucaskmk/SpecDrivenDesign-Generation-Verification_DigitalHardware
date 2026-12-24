import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

CSR_MSCRATCH = 0x340
OP_NONE = 0x0
OP_RW = 0x1
OP_RS = 0x2

OLD_VALUE = 0xF0F0A5A5
SET_MASK = 0x3C3C0FF0
# OR result. It differs from no write (0xF0F0A5A5), replacement (0x3C3C0FF0),
# clearing (0xC0C0A005) and toggling (0xCCCCAA55).
EXPECTED_VALUE = 0xFCFCAFF5


def drive_idle(dut):
    """Drive every non-clock, non-reset input to its inactive value."""
    dut.csr_valid.value = 0
    dut.csr_op.value = OP_NONE
    dut.csr_addr.value = CSR_MSCRATCH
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


def check_read(dut, expected, context):
    observed = int(dut.csr_rdata.value)
    assert observed == expected, (
        f"{context}: expected csr_rdata 0x{expected:08X}, observed 0x{observed:08X}"
    )


def check_legal(dut, context):
    observed = int(dut.csr_illegal.value)
    assert observed == 0, f"{context}: expected csr_illegal 0, observed {observed}"


@cocotb.test()
async def rs_sets_requested_bits_and_preserves_old_bits(dut):
    """A valid RS access to mscratch stores the old value ORed with the mask."""
    drive_idle(dut)
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset while clk is low.
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Support: preload mscratch with a legal RW write.
    dut.csr_valid.value = 1
    dut.csr_op.value = OP_RW
    dut.csr_addr.value = CSR_MSCRATCH
    dut.csr_wdata.value = OLD_VALUE
    dut.csr_src_nonzero.value = 1
    await Timer(1, unit="ns")
    check_legal(dut, "RW preload before the edge")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_read(dut, OLD_VALUE, "RW preload after the edge")

    await FallingEdge(dut.clk)

    # Focal access: RS with a nonzero source.
    dut.csr_valid.value = 1
    dut.csr_op.value = OP_RS
    dut.csr_addr.value = CSR_MSCRATCH
    dut.csr_wdata.value = SET_MASK
    dut.csr_src_nonzero.value = 1
    await Timer(1, unit="ns")
    check_legal(dut, "RS access before the edge")
    check_read(dut, OLD_VALUE, "RS access before the edge")

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_read(dut, EXPECTED_VALUE, "RS access after the edge")

    await FallingEdge(dut.clk)
    drive_idle(dut)

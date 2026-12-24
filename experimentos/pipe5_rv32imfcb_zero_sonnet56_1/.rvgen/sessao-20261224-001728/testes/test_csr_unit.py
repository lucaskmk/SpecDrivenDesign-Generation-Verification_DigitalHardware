import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_mstatus_reset_value(dut):
    """While reset is asserted, mstatus reads its reset value on csr_rdata."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_valid.value = 0
    dut.csr_op.value = 0x0
    dut.csr_addr.value = 0x300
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

    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    assert observed == 0x00003800, (
        f"mstatus during reset: expected 0x00003800, observed 0x{observed:08X}"
    )

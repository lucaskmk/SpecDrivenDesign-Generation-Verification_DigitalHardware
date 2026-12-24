import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def csr_valid_low_suppresses_rw_write(dut):
    """An otherwise legal RW request with csr_valid low leaves mscratch unchanged."""
    mscratch_addr = 0x340
    established_value = 0xA5C3961E
    rejected_value = 0x5A3C69E1

    def check_rdata(expected, context):
        observed = int(dut.csr_rdata.value)
        assert observed == expected, (
            f"{context}: expected csr_rdata 0x{expected:08X}, observed 0x{observed:08X}"
        )

    def check_legal(context):
        observed = int(dut.csr_illegal.value)
        assert observed == 0, f"{context}: expected csr_illegal 0, observed {observed}"

    # Drive every input to a known, inactive value and assert reset.
    dut.rst.value = 1
    dut.csr_valid.value = 0
    dut.csr_op.value = 0x0
    dut.csr_addr.value = mscratch_addr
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

    # Release reset while clk is low.
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Support path: a normal legal RW write makes later retention distinguishable.
    dut.csr_valid.value = 1
    dut.csr_op.value = 0x1
    dut.csr_addr.value = mscratch_addr
    dut.csr_wdata.value = established_value
    dut.csr_src_nonzero.value = 1
    await Timer(1, unit="ns")
    check_legal("Setup write request")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_rdata(established_value, "mscratch after setup write")

    # Focal request: complete RW to mscratch, but csr_valid is deasserted.
    await FallingEdge(dut.clk)
    dut.csr_valid.value = 0
    dut.csr_wdata.value = rejected_value
    await Timer(1, unit="ns")
    check_legal("RW request with csr_valid low")
    check_rdata(established_value, "mscratch before the edge with csr_valid low")

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_rdata(established_value, "mscratch after the edge with csr_valid low")

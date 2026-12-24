import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def csr_illegal_on_write_to_read_only_csr(dut):
    """A valid RW access to read-only mhartid raises csr_illegal combinationally."""
    # Known idle values on every input; clk stays low so no edge ever occurs.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_valid.value = 0
    dut.csr_op.value = 0x0
    dut.csr_addr.value = 0x000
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

    # Asynchronous reset entry and release.
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Present an RW write attempt to mhartid (address bits 11:10 = "11").
    dut.csr_valid.value = 1
    dut.csr_op.value = 0x1
    dut.csr_addr.value = 0xF14
    dut.csr_wdata.value = 0x00000001
    dut.csr_src_nonzero.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.csr_illegal.value)
    assert observed == 1, (
        "csr_illegal for a valid RW write to read-only mhartid (0xF14): "
        f"expected 1, observed {observed}"
    )

import cocotb
from cocotb.triggers import Timer


MCAUSE_ADDR = 0x342
CAUSE_ECALL_M = 0x0000000B  # Environment call from M-mode (decimal 11)


@cocotb.test()
async def test_ecall_commit_records_mcause(dut):
    """A valid ECALL records cause code 11 in mcause at its commit edge."""
    # clk is driven manually so that exactly one rising edge occurs.
    dut.clk.value = 0
    dut.valid.value = 0
    dut.pc.value = 0x00000120
    # raw_instr is only recorded for illegal instructions; it is unused here.
    dut.raw_instr.value = 0x00000000
    dut.mem_addr.value = 0x00000000
    dut.is_csr.value = 0
    dut.csr_write.value = 0
    dut.funct3.value = 0x0
    dut.csr_addr.value = MCAUSE_ADDR
    dut.csr_wdata.value = 0x00000000
    dut.illegal.value = 0
    dut.is_ecall.value = 0
    dut.is_ebreak.value = 0
    dut.is_mret.value = 0
    dut.load_misaligned.value = 0
    dut.store_misaligned.value = 0
    dut.fp_we.value = 0
    dut.fp_flags_we.value = 0
    dut.fp_flags.value = 0x00
    dut.rst.value = 1
    await Timer(5, unit="ns")

    # Release the asynchronous reset while clk is low, away from any edge.
    dut.rst.value = 0
    await Timer(5, unit="ns")

    # Present one valid ECALL as the only active cause.
    dut.is_ecall.value = 1
    dut.valid.value = 1
    await Timer(5, unit="ns")

    # Before the edge, mcause must still show its reset value.
    observed = int(dut.csr_rdata.value)
    assert observed == 0x00000000, (
        f"mcause before the ECALL commit edge: expected 0x00000000, "
        f"observed 0x{observed:08X}"
    )

    # The single rising edge commits the ECALL.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Remove the instruction; mcause stays selected and no edge follows.
    dut.valid.value = 0
    dut.is_ecall.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    assert observed == CAUSE_ECALL_M, (
        f"mcause after the ECALL commit edge: expected "
        f"0x{CAUSE_ECALL_M:08X}, observed 0x{observed:08X}"
    )

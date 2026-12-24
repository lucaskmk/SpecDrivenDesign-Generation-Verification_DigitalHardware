import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_csr_plain_write_commits_to_mscratch(dut):
    """A committed plain CSR write stores the full csr_wdata in mscratch."""
    mscratch_addr = 0x340
    operand = 0xC35A96E1

    # clk is driven manually so that exactly one rising edge commits the write.
    dut.clk.value = 0
    dut.valid.value = 0
    dut.pc.value = 0x00000000
    # raw_instr is only recorded on an illegal-instruction trap; unused here.
    dut.raw_instr.value = 0x00000000
    dut.mem_addr.value = 0x00000000
    dut.is_csr.value = 0
    dut.csr_write.value = 0
    dut.funct3.value = 0x1
    dut.csr_addr.value = mscratch_addr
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
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Asynchronous reset pulse, released while clk is low.
    dut.rst.value = 1
    await Timer(2, unit="ns")
    dut.rst.value = 0
    await Timer(2, unit="ns")

    # Present one valid CSR plain write (funct3[1:0] = 01) to mscratch.
    dut.csr_wdata.value = operand
    dut.is_csr.value = 1
    dut.csr_write.value = 1
    dut.valid.value = 1
    await Timer(4, unit="ns")

    # Before the edge the read port must still show the old value.
    expected_old = 0x00000000
    observed_old = int(dut.csr_rdata.value)
    assert observed_old == expected_old, (
        f"mscratch before commit: expected 0x{expected_old:08X}, "
        f"observed 0x{observed_old:08X}"
    )

    # Single rising edge: the write commits here.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Remove the instruction and its operand; keep mscratch selected.
    dut.valid.value = 0
    dut.is_csr.value = 0
    dut.csr_write.value = 0
    dut.csr_wdata.value = 0x00000000
    await Timer(1, unit="ns")

    observed_new = int(dut.csr_rdata.value)
    assert observed_new == operand, (
        f"mscratch after committed plain write: expected 0x{operand:08X}, "
        f"observed 0x{observed_new:08X}"
    )

    # Leave the clock low and the unit idle.
    dut.clk.value = 0
    await Timer(1, unit="ns")

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_mstatus_read_value(dut):
    """While rst is high, mstatus reads its reset value without a clock edge."""
    # clk is held low: the reset is asynchronous and needs no rising edge.
    dut.clk.value = 0
    dut.valid.value = 0
    dut.pc.value = 0x00000000
    dut.raw_instr.value = 0x00000000
    dut.mem_addr.value = 0x00000000
    dut.is_csr.value = 0
    dut.csr_write.value = 0
    dut.funct3.value = 0x0
    dut.csr_addr.value = 0x300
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

    await Timer(1, unit="ns")

    expected = 0x00003800  # MPP=11, FS=01, MIE=0, MPIE=0
    observed = int(dut.csr_rdata.value)
    assert observed == expected, (
        f"mstatus during reset: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )

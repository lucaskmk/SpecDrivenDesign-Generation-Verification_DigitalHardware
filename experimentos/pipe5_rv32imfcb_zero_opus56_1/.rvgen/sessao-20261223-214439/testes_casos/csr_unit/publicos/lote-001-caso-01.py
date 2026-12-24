import cocotb
from cocotb.triggers import Timer


MSTATUS_ADDR = 0x300
MISA_ADDR = 0x301

MSTATUS_RESET_VALUE = 0x00003800  # MPP=11, FS=01, MIE=0, MPIE=0
MISA_VALUE = 0x40001126  # RV32 with I, M, F, C, B


@cocotb.test()
async def test_csr_read_selects_misa_by_address(dut):
    """Changing only csr_addr from mstatus to misa selects the misa constant."""
    # clk is held low for the whole test: no clock edge ever occurs.
    dut.clk.value = 0
    dut.valid.value = 0
    dut.pc.value = 0x00000000
    dut.raw_instr.value = 0x00000000
    dut.mem_addr.value = 0x00000000
    dut.is_csr.value = 0
    dut.csr_write.value = 0
    dut.funct3.value = 0x0
    dut.csr_addr.value = MSTATUS_ADDR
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

    # Support: baseline read of mstatus in the asynchronous reset state.
    observed = int(dut.csr_rdata.value)
    assert observed == MSTATUS_RESET_VALUE, (
        f"baseline mstatus read (csr_addr=0x{MSTATUS_ADDR:03X}): "
        f"expected 0x{MSTATUS_RESET_VALUE:08X}, observed 0x{observed:08X}"
    )

    # Focal stimulus: only csr_addr changes, every other input is unchanged.
    dut.csr_addr.value = MISA_ADDR

    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    assert observed == MISA_VALUE, (
        f"misa read after changing only csr_addr to 0x{MISA_ADDR:03X}: "
        f"expected 0x{MISA_VALUE:08X}, observed 0x{observed:08X}"
    )

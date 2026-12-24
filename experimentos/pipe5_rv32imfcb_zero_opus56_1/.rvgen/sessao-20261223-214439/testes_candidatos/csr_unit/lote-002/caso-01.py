import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ecall_asserts_trap_combinationally(dut):
    """Activating only is_ecall on a valid instruction asserts trap without a clock edge."""
    # clk is held low for the whole scenario: no rising edge ever occurs.
    dut.clk.value = 0
    dut.valid.value = 0
    dut.pc.value = 0x00000020
    # raw_instr is only trap-value data for illegal instructions; unused here.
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

    # Asynchronous reset, applied and released with clk low and valid low.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support baseline: ordinary valid instruction with no active cause.
    dut.valid.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.trap.value)
    assert observed == 0, (
        "trap for a valid instruction with no active cause: "
        f"expected 0, observed {observed}"
    )

    # Focal stimulus: only is_ecall changes.
    dut.is_ecall.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.trap.value)
    assert observed == 1, (
        "trap for a valid instruction with is_ecall active, before any "
        f"rising clock edge: expected 1, observed {observed}"
    )

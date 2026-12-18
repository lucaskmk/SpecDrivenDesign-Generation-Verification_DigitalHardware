import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_csr_unit_mstatus_warl_masking(dut):
    """Verify WARL field masking on explicit synchronous CSRRW writes to mstatus."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.csr_addr.value = 0x300
    dut.csr_op.value = 0x1
    dut.is_csr.value = 0
    dut.rs1_addr.value = 0x01
    dut.rs1_data.value = 0x00000000
    dut.trap_enter.value = 0
    dut.trap_cause.value = 0x00000000
    dut.trap_pc.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.is_mret.value = 0
    dut.instret_inc.value = 0

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Cycle 1: unconditional register write (CSRRW) of 0xFFFFFFFF to mstatus (0x300)
    dut.csr_addr.value = 0x300
    dut.csr_op.value = 0x1
    dut.is_csr.value = 1
    dut.rs1_addr.value = 0x01
    dut.rs1_data.value = 0xFFFFFFFF
    await Timer(1, unit="ns")

    illegal_ones = int(dut.csr_illegal.value)
    assert illegal_ones == 0, (
        f"csr_illegal asserted during CSRRW 0xFFFFFFFF to mstatus: expected 0, got {illegal_ones}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    mstatus_after_ones = int(dut.csr_rdata.value)
    expected_ones = 0x00001888
    assert mstatus_after_ones == expected_ones, (
        f"mstatus WARL mismatch after 0xFFFFFFFF write: "
        f"expected 0x{expected_ones:08X}, got 0x{mstatus_after_ones:08X}"
    )

    # Cycle 2: unconditional register write (CSRRW) of 0x00000000 to mstatus (0x300)
    dut.rs1_data.value = 0x00000000
    await Timer(1, unit="ns")

    illegal_zeros = int(dut.csr_illegal.value)
    assert illegal_zeros == 0, (
        f"csr_illegal asserted during CSRRW 0x00000000 to mstatus: expected 0, got {illegal_zeros}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    mstatus_after_zeros = int(dut.csr_rdata.value)
    expected_zeros = 0x00001800
    assert mstatus_after_zeros == expected_zeros, (
        f"mstatus WARL mismatch after 0x00000000 write: "
        f"expected 0x{expected_zeros:08X}, got 0x{mstatus_after_zeros:08X}"
    )

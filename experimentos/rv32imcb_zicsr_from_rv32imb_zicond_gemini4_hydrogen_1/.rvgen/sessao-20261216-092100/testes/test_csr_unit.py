import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_csr_unit_reset_mstatus(dut):
    """Verify asynchronous reset exposes mstatus reset value on csr_rdata."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x300
    dut.csr_op.value = 0x0
    dut.is_csr.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs1_data.value = 0x00000000
    dut.trap_enter.value = 0
    dut.trap_cause.value = 0x00000000
    dut.trap_pc.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.is_mret.value = 0
    dut.instret_inc.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    expected = 0x00001800
    assert observed == expected, (
        f"mstatus reset mismatch on csr_rdata: expected 0x{expected:08X}, got 0x{observed:08X}"
    )

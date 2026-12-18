import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_reads_mstatus(dut):
    # Drive every input to a known value. clk is held stable (no edge):
    # rst is asynchronous and csr_rdata is combinational, so the reset
    # value is observable without any clock transition.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x300  # mstatus
    dut.sys_op.value = 0x0
    dut.rs1_data.value = 0x00000000
    dut.zimm.value = 0x0
    dut.trap_en.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.mret.value = 0
    dut.instret_inc.value = 0

    await Timer(1, unit="ns")

    # Reset value of mstatus: MIE = 0, MPIE = 0, MPP = "11" -> 0x00001800.
    observed = int(dut.csr_rdata.value)
    assert observed == 0x00001800, (
        f"expected mstatus reset value 0x00001800, observed 0x{observed:08X}"
    )

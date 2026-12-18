import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_csr_unit_reset_mstatus(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x300
    dut.csr_op.value = 0x2
    dut.csr_wdata.value = 0x00000000
    dut.csr_we_req.value = 0
    dut.csr_commit.value = 0
    dut.fp_commit.value = 0
    dut.fp_flags_in.value = 0x00
    dut.fp_dirty.value = 0
    dut.trap_enter.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.mret_exec.value = 0
    dut.instret_inc.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.csr_rdata.value)
    assert observed == 0x00003800, (
        f"Expected csr_rdata=0x00003800 for mstatus (0x300) during async reset, "
        f"got 0x{observed:08X}"
    )

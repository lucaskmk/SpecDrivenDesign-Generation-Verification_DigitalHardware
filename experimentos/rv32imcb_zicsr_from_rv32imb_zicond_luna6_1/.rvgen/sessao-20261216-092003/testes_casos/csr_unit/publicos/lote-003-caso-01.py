import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_zero_source_csrrs_cycle_alias_is_legal(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_req.value = 1
    dut.csr_addr.value = 0xC00
    dut.csr_funct3.value = 0x2
    dut.csr_rs1_data.value = 0x00000000
    dut.csr_zimm.value = 0x0
    dut.trap_enter.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_tval.value = 0x00000000
    dut.mret.value = 0
    dut.retire.value = 0

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    assert int(dut.csr_illegal.value) == 0, (
        f"Expected csr_illegal 0 for zero-source CSRRS to cycle, "
        f"got {int(dut.csr_illegal.value)}"
    )

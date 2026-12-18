import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_active_request_to_nonexistent_csr_is_illegal(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_req.value = 1
    dut.csr_addr.value = 0x304
    dut.csr_funct3.value = 0x1
    dut.csr_rs1_data.value = 0x000000A5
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

    assert int(dut.csr_illegal.value) == 1, (
        f"Expected csr_illegal 1 for nonexistent CSR 0x304, "
        f"got {int(dut.csr_illegal.value)}"
    )
    assert int(dut.csr_read_data.value) == 0x00000000, (
        f"Expected csr_read_data 0x00000000 for nonexistent CSR 0x304, "
        f"got 0x{int(dut.csr_read_data.value):08X}"
    )

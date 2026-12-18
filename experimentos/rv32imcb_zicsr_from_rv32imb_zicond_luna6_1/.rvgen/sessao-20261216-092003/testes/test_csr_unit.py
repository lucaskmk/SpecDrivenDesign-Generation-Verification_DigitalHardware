import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_misa_reset_value(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_req.value = 1
    dut.csr_addr.value = 0x301
    dut.csr_funct3.value = 0x1
    dut.csr_rs1_data.value = 0x00000000
    dut.csr_zimm.value = 0x0
    dut.trap_enter.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_tval.value = 0x00000000
    dut.mret.value = 0
    dut.retire.value = 0

    await Timer(1, unit="ns")

    assert int(dut.csr_read_data.value) == 0x40001106, (
        f"Expected reset misa 0x40001106, got 0x{int(dut.csr_read_data.value):08X}"
    )

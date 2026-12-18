import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_addi_result(dut):
    dut.instr.value = 0x00718293  # ADDI x5, x3, 7
    dut.is_compressed.value = 0
    dut.compressed_illegal.value = 0
    dut.raw_instr.value = 0x00718293
    dut.pc.value = 0x00000000
    dut.rs1_data.value = 0x0000000A
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    dut.csr_read_data.value = 0x00000000
    dut.csr_illegal.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.rd_data.value)
    assert observed == 0x00000011, f"Expected rd_data 0x00000011, observed 0x{observed:08X}"

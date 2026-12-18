import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_auipc_pc_relative_result(dut):
    program = assemble_rv32imcb_zicond_zicsr("auipc x13, 0x12345")
    instr = program[0]
    current_pc = 0x00000234

    dut.instr.value = instr
    dut.is_compressed.value = 0
    dut.compressed_illegal.value = 0
    dut.raw_instr.value = instr
    dut.pc.value = current_pc
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    dut.csr_read_data.value = 0x00000000
    dut.csr_illegal.value = 0

    await Timer(1, unit="ns")

    observed_rd_addr = int(dut.rd_addr.value)
    assert observed_rd_addr == 13, (
        f"Expected rd_addr 0x0D, observed 0x{observed_rd_addr:02X}"
    )

    observed_rd_write = int(dut.rd_write.value)
    assert observed_rd_write == 1, (
        f"Expected rd_write 1, observed {observed_rd_write}"
    )

    expected_result = 0x12345234
    observed_result = int(dut.rd_data.value)
    assert observed_result == expected_result, (
        f"Expected rd_data 0x{expected_result:08X}, "
        f"observed 0x{observed_result:08X}"
    )

    observed_exception = int(dut.exception.value)
    assert observed_exception == 0, (
        f"Expected exception 0, observed {observed_exception}"
    )

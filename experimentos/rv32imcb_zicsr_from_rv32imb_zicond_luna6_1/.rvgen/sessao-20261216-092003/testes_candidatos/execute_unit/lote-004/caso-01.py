import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_addi_negative_immediate_sign_extension(dut):
    program = assemble_rv32imcb_zicond_zicsr("addi x5, x3, -7")
    instr = program[0]

    dut.instr.value = instr
    dut.is_compressed.value = 0
    dut.compressed_illegal.value = 0
    dut.raw_instr.value = instr
    dut.pc.value = 0x00000000
    dut.rs1_data.value = 0x00000014
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    dut.csr_read_data.value = 0x00000000
    dut.csr_illegal.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.rd_data.value)
    assert observed == 0x0000000D, (
        f"Expected sign-extended ADDI result 0x0000000D, observed 0x{observed:08X}"
    )
    assert int(dut.rd_write.value) == 1, "Expected rd_write to be asserted"
    assert int(dut.exception.value) == 0, "Expected exception to be deasserted"

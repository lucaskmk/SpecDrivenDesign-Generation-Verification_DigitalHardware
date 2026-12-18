import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_compressed_addi_sequential_pc(dut):
    compressed_program = assemble_rv32imcb_zicond_zicsr("c.addi x5, 1")
    canonical_program = assemble_rv32imcb_zicond_zicsr("addi x5, x5, 1")

    raw_compressed_instr = compressed_program[min(compressed_program)]
    canonical_instr = canonical_program[min(canonical_program)]

    dut.instr.value = canonical_instr
    dut.is_compressed.value = 1
    dut.compressed_illegal.value = 0
    dut.raw_instr.value = raw_compressed_instr
    dut.pc.value = 0x12345678
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    dut.csr_read_data.value = 0x00000000
    dut.csr_illegal.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.next_pc.value)
    expected = 0x1234567A
    assert observed == expected, (
        f"Expected next_pc 0x{expected:08X}, observed 0x{observed:08X}"
    )

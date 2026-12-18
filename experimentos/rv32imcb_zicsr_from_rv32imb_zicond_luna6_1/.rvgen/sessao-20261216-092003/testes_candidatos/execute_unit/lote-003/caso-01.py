import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_plain_fence_executes_as_nop(dut):
    program = assemble_rv32imcb_zicond_zicsr("fence")
    instruction = program[0]

    dut.instr.value = instruction
    dut.is_compressed.value = 0
    dut.compressed_illegal.value = 0
    dut.raw_instr.value = instruction
    dut.pc.value = 0x00000000
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    dut.csr_read_data.value = 0x00000000
    dut.csr_illegal.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.exception.value)
    assert observed == 0, f"Expected exception 0, observed {observed}"

    observed = int(dut.next_pc.value)
    assert observed == 0x00000004, (
        f"Expected next_pc 0x00000004, observed 0x{observed:08X}"
    )

    observed = int(dut.rd_write.value)
    assert observed == 0, f"Expected rd_write 0, observed {observed}"

    observed = int(dut.data_write.value)
    assert observed == 0, f"Expected data_write 0, observed {observed}"

    observed = int(dut.rd_data.value)
    assert observed == 0x00000000, (
        f"Expected rd_data 0x00000000, observed 0x{observed:08X}"
    )

    observed = int(dut.data_addr.value)
    assert observed == 0x00000000, (
        f"Expected data_addr 0x00000000, observed 0x{observed:08X}"
    )

    observed = int(dut.data_write_data.value)
    assert observed == 0x00000000, (
        f"Expected data_write_data 0x00000000, observed 0x{observed:08X}"
    )

    observed = int(dut.data_width.value)
    assert observed == 0x2, f"Expected data_width 0x2, observed 0x{observed:X}"

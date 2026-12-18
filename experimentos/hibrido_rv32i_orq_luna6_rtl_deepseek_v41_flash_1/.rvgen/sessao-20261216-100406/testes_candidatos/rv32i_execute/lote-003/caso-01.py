import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def lui_x0_asserts_rd_write(dut):
    program = assemble_rv32i("lui x0, 0x12345")

    dut.pc.value = 0x00000000
    dut.instr_data.value = program[0x00000000]
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed_rd_addr = int(dut.rd_addr.value)
    assert observed_rd_addr == 0, (
        f"expected rd_addr=0x0, observed 0x{observed_rd_addr:X}"
    )

    observed_rd_write = int(dut.rd_write.value)
    assert observed_rd_write == 1, (
        f"expected rd_write=1, observed {observed_rd_write}"
    )

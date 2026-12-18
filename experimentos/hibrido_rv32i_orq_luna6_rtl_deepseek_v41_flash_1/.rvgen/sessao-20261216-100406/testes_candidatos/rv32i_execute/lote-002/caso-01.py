import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_lui_places_u_immediate(dut):
    program = assemble_rv32i("lui x7, 0x5A3C7")

    dut.pc.value = 0x00000000
    dut.instr_data.value = program[0x00000000]
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    expected = 0x5A3C7000
    observed_write = int(dut.rd_write.value)
    assert observed_write == 1, (
        f"expected rd_write=0x1, observed 0x{observed_write:X}"
    )

    observed_data = int(dut.rd_data.value)
    assert observed_data == expected, (
        f"expected rd_data=0x{expected:08X}, observed 0x{observed_data:08X}"
    )

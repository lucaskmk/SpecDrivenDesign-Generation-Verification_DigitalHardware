import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_add_instruction_field_routing(dut):
    program = assemble_rv32i("add x21, x7, x13")

    dut.pc.value = 0x00000000
    dut.instr_data.value = 0x00000000
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    fetch_pc = int(dut.pc.value)
    dut.instr_data.value = program[fetch_pc]

    await Timer(1, unit="ns")

    observed_rs1 = int(dut.rs1_addr.value)
    assert observed_rs1 == 0x07, (
        f"expected rs1_addr=0x07, observed 0x{observed_rs1:02X}"
    )

    observed_rs2 = int(dut.rs2_addr.value)
    assert observed_rs2 == 0x0D, (
        f"expected rs2_addr=0x0D, observed 0x{observed_rs2:02X}"
    )

    observed_rd = int(dut.rd_addr.value)
    assert observed_rd == 0x15, (
        f"expected rd_addr=0x15, observed 0x{observed_rd:02X}"
    )

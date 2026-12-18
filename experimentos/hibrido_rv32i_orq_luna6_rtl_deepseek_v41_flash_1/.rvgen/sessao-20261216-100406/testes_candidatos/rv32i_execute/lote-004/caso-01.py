import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_auipc_pc_relative_result(dut):
    program = assemble_rv32i(
        """
        addi x0, x0, 0
        auipc x5, 0x12345
        """
    )

    pc = 0x00000004
    dut.pc.value = pc
    dut.instr_data.value = program[pc]
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    expected = 0x12345004
    observed = int(dut.rd_data.value)
    assert observed == expected, (
        f"expected rd_data=0x{expected:08X}, observed 0x{observed:08X}"
    )

    write_observed = int(dut.rd_write.value)
    assert write_observed == 1, (
        f"expected rd_write=1, observed {write_observed}"
    )

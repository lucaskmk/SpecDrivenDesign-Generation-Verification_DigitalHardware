import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_pc_stays_at_reset_address_on_reset_release(dut):
    program = assemble_rv32i("addi x1, x0, 1")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    reset_pc = int(dut.instr_addr.value)
    assert reset_pc == 0x00000000, (
        f"expected reset instr_addr=0x00000000, observed 0x{reset_pc:08X}"
    )

    dut.instr_data.value = program[reset_pc]
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0x00000000, (
        f"expected instr_addr=0x00000000 after reset release without a clock "
        f"transition, observed 0x{observed_pc:08X}"
    )

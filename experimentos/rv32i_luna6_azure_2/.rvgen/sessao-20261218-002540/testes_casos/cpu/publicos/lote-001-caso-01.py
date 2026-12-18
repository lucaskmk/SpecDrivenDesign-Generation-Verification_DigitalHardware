import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def non_control_instruction_advances_pc_sequentially(dut):
    program = assemble_rv32i("addi x0, x0, 0\naddi x0, x0, 0")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected starting instr_addr 0x00000000, observed 0x{observed:08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    current_pc = int(dut.instr_addr.value)
    assert current_pc == 0x00000000, (
        f"expected current instr_addr 0x00000000, observed 0x{current_pc:08X}"
    )
    dut.instr_data.value = program[current_pc]
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"expected sequential instr_addr 0x00000004, observed 0x{observed:08X}"
    )

    dut.instr_data.value = program[observed]
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"expected instr_addr to remain 0x00000004 before the next edge, "
        f"observed 0x{observed:08X}"
    )

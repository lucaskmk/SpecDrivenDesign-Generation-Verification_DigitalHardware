import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def non_memory_instruction_drives_default_data_bus(dut):
    program = assemble_rv32i("addi x1, x0, 7\naddi x2, x0, 9")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.data_write.value)
    assert observed == 0, f"expected data_write 0x0, observed 0x{observed:X}"

    observed = int(dut.data_addr.value)
    assert observed == 0x00000000, (
        f"expected data_addr 0x00000000, observed 0x{observed:08X}"
    )

    observed = int(dut.data_write_data.value)
    assert observed == 0x00000000, (
        f"expected data_write_data 0x00000000, observed 0x{observed:08X}"
    )

    observed = int(dut.data_width.value)
    assert observed == 0x2, f"expected data_width 0x2, observed 0x{observed:X}"

    dut.clk.value = 1
    await Timer(1, unit="ns")

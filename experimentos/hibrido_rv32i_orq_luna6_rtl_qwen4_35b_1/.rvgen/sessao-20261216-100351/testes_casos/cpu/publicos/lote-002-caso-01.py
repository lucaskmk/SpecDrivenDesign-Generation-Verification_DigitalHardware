import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def reset_suppresses_store_and_presents_idle_data_bus(dut):
    program = assemble_rv32i(
        "sw x0, 0(x0)\n"
        "addi x0, x0, 0"
    )

    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0x00000000

    # Assert asynchronous reset while the clock is held low.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Supply the assembled instruction at the current fetch address.
    pc = int(dut.instr_addr.value)
    dut.instr_data.value = program[pc]
    await Timer(1, unit="ns")

    observed_write = int(dut.data_write.value)
    assert observed_write == 0, (
        f"expected data_write 0, observed {observed_write}"
    )

    observed_addr = int(dut.data_addr.value)
    assert observed_addr == 0x00000000, (
        f"expected data_addr 0x00000000, observed 0x{observed_addr:08X}"
    )

    observed_width = int(dut.data_width.value)
    assert observed_width == 0x2, (
        f"expected data_width 0x2, observed 0x{observed_width:X}"
    )

    observed_write_data = int(dut.data_write_data.value)
    assert observed_write_data == 0x00000000, (
        f"expected data_write_data 0x00000000, "
        f"observed 0x{observed_write_data:08X}"
    )

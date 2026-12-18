import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def non_store_suppresses_data_write_during_execution(dut):
    program = assemble_rv32i(
        "addi x1, x0, 7\n"
        "halt: jal x0, halt"
    )

    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    dut.rst.value = 1
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"expected reset instr_addr 0x00000000, observed 0x{pc:08X}"
    )
    dut.instr_data.value = program[pc]

    dut.rst.value = 0
    await Timer(1, unit="ns")

    assert int(dut.data_write.value) == 0, (
        "expected data_write 0 for the arithmetic instruction during ordinary "
        f"execution, observed {int(dut.data_write.value)}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc in program, f"expected a program instruction at PC 0x{pc:08X}"
    dut.instr_data.value = program[pc]

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def reset_suppresses_data_write(dut):
    # Legal RV32I store instruction as the instruction input. During reset
    # the CPU must not issue the store, so data_write has to remain '0'.
    program = assemble_rv32i("sw x1, 0(x0)")
    instr_word = int(program[0])

    # Drive all inputs to known values before observing any output.
    dut.rst.value = 1
    dut.instr_data.value = instr_word
    dut.data_read_data.value = 0x12345678
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Observe before the first rising edge of clk; async reset is level-sensitive.
    # The PC-zero reset fact is already witnessed elsewhere and is not re-asserted here.
    await Timer(1, unit="ns")
    assert int(dut.data_write.value) == 0, (
        f"expected data_write=0 while rst=1, observed {int(dut.data_write.value)}"
    )

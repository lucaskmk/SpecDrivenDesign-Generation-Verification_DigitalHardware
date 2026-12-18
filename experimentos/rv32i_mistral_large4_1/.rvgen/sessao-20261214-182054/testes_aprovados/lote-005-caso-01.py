import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i

RESET_PC = 0x00000000


@cocotb.test()
async def jal_x0_zero_holds_reset_pc(dut):
    # Legal halt loop at the reset PC: JAL x0, 0 keeps next PC = current PC.
    program = assemble_rv32i("halt: jal x0, halt")
    halt_word = program[0]

    # Drive every input to a known value before any observation.
    dut.rst.value = 1
    dut.instr_data.value = halt_word
    dut.data_read_data.value = 0x12345678
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous active-high reset forces the architectural PC output to zero.
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == RESET_PC, (
        f"expected instr_addr=0x{RESET_PC:08X} during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # Release reset mid-cycle; before the first post-release rising edge the PC must still be zero.
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == RESET_PC, (
        f"expected instr_addr=0x{RESET_PC:08X} before first post-release edge, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # Execute the halt instruction for several cycles: JAL x0, 0 must not advance the PC.
    for _ in range(5):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        assert int(dut.instr_addr.value) == RESET_PC, (
            f"expected instr_addr=0x{RESET_PC:08X} after JAL x0, 0 edge, "
            f"observed 0x{int(dut.instr_addr.value):08X}"
        )

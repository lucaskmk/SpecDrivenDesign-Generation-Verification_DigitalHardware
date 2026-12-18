import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sequential_pc_advances_by_four(dut):
    """After reset, instr_addr advances by four for each completed sequential instruction."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Legal, non-writing no-op program: every instruction writes x0, which is ignored,
    # so the only architectural effect observed is the sequential PC advancement.
    program = assemble_rv32i(
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
    )

    # Drive every input to a known value before any observation.
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # Asynchronous reset: no rising edge is required before observing it.
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 while rst=1, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # Deassert reset and present the instruction at PC 0 before the next edge.
    # No await happens between these assignments, so no clock edge can intervene.
    dut.rst.value = 0
    dut.instr_data.value = program[0]
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 after reset deassertion, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    expected_pc = 0
    for _ in range(5):
        # Supply the instruction word for the PC currently presented.
        dut.instr_data.value = program[expected_pc]
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        expected_pc = (expected_pc + 4) & 0xFFFFFFFF
        assert int(dut.instr_addr.value) == expected_pc, (
            f"expected instr_addr=0x{expected_pc:08X} after a completed "
            f"sequential instruction, observed 0x{int(dut.instr_addr.value):08X}"
        )

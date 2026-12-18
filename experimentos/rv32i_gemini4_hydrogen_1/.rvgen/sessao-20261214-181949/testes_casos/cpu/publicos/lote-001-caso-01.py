import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_cpu_sequential_pc_advance_after_reset(dut):
    """Verify instr_addr advances by 0x00000004 per non-control-transfer instruction while data_write stays 0."""
    program = assemble_rv32i(
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "halt: jal x0, halt\n"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    reset_pc = int(dut.instr_addr.value)
    assert reset_pc == 0x00000000, (
        f"Expected instr_addr=0x00000000 while rst=1, got 0x{reset_pc:08X}"
    )
    reset_dw = int(dut.data_write.value)
    assert reset_dw == 0, f"Expected data_write=0 while rst=1, got {reset_dw}"

    dut.rst.value = 0
    dut.instr_data.value = program[0x00000000]
    await Timer(1, unit="ns")

    expected_pcs = [0x00000000, 0x00000004, 0x00000008, 0x0000000C]
    for idx in range(len(expected_pcs) - 1):
        current_pc = int(dut.instr_addr.value)
        expected_pc = expected_pcs[idx]
        assert current_pc == expected_pc, (
            f"Expected instr_addr=0x{expected_pc:08X} before cycle {idx}, "
            f"got 0x{current_pc:08X}"
        )

        dut.instr_data.value = program[current_pc]
        await Timer(1, unit="ns")

        dw_before = int(dut.data_write.value)
        assert dw_before == 0, (
            f"Expected data_write=0 during instruction at 0x{current_pc:08X}, "
            f"got {dw_before}"
        )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        next_pc = int(dut.instr_addr.value)
        expected_next = expected_pcs[idx + 1]
        assert next_pc == expected_next, (
            f"Expected instr_addr=0x{expected_next:08X} after instruction at "
            f"0x{current_pc:08X}, got 0x{next_pc:08X}"
        )

        dw_after = int(dut.data_write.value)
        assert dw_after == 0, (
            f"Expected data_write=0 after cycle {idx}, got {dw_after}"
        )

    halt_pc = 0x0000000C
    dut.instr_data.value = program[halt_pc]
    await Timer(1, unit="ns")

    dw_halt_before = int(dut.data_write.value)
    assert dw_halt_before == 0, (
        f"Expected data_write=0 at halt jump 0x{halt_pc:08X}, got {dw_halt_before}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed_halt_pc = int(dut.instr_addr.value)
    assert observed_halt_pc == halt_pc, (
        f"Expected instr_addr=0x{halt_pc:08X} to remain halted, "
        f"got 0x{observed_halt_pc:08X}"
    )
    dw_halt_after = int(dut.data_write.value)
    assert dw_halt_after == 0, (
        f"Expected data_write=0 after halt jump, got {dw_halt_after}"
    )

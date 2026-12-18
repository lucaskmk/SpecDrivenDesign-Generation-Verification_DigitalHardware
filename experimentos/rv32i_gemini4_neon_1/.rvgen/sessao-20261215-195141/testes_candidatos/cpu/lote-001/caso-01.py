import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sequential_pc_advancement_after_reset(dut):
    """Verify sequential RV32I no-ops advance instr_addr by 0x00000004 per cycle with data_write=0."""
    program = assemble_rv32i(
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0"
    )

    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    initial_pc = int(dut.instr_addr.value)
    assert initial_pc == 0x00000000, (
        f"Expected instr_addr=0x00000000 after reset release, got 0x{initial_pc:08X}"
    )
    initial_write = int(dut.data_write.value)
    assert initial_write == 0, (
        f"Expected data_write=0 after reset release, got {initial_write}"
    )

    expected_pcs = (0x00000004, 0x00000008, 0x0000000C, 0x00000010)
    for expected_next_pc in expected_pcs:
        current_pc = int(dut.instr_addr.value)
        assert current_pc in program, (
            f"Unexpected instruction fetch address 0x{current_pc:08X} outside sequential program"
        )
        dut.instr_data.value = program[current_pc]
        await Timer(1, unit="ns")

        pre_edge_write = int(dut.data_write.value)
        assert pre_edge_write == 0, (
            f"Expected data_write=0 during sequential no-op at 0x{current_pc:08X}, "
            f"got {pre_edge_write}"
        )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == expected_next_pc, (
            f"Expected instr_addr=0x{expected_next_pc:08X} after instruction at "
            f"0x{current_pc:08X}, got 0x{observed_pc:08X}"
        )

        post_edge_write = int(dut.data_write.value)
        assert post_edge_write == 0, (
            f"Expected data_write=0 after advancing to 0x{observed_pc:08X}, "
            f"got {post_edge_write}"
        )

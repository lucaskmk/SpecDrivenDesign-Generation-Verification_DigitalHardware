import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_cpu_sequential_pc_after_reset(dut):
    """Verify sequential PC advancement by 4 bytes and inactive data_write after reset deassertion."""
    program = assemble_rv32imb_zicond(
        "addi x1, x0, 1\n"
        "addi x2, x1, 2\n"
        "addi x3, x2, 3\n"
        "addi x4, x3, 4\n"
        "addi x5, x4, 5\n"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    await Timer(1, unit="ns")

    pc_reset = int(dut.instr_addr.value)
    assert pc_reset == 0x00000000, (
        f"Expected instr_addr=0x00000000 while rst=1, got 0x{pc_reset:08X}"
    )
    wr_reset = int(dut.data_write.value)
    assert wr_reset == 0, (
        f"Expected data_write=0 while rst=1, got {wr_reset}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    pc_init = int(dut.instr_addr.value)
    assert pc_init == 0x00000000, (
        f"Expected instr_addr=0x00000000 immediately after reset release, got 0x{pc_init:08X}"
    )
    wr_init = int(dut.data_write.value)
    assert wr_init == 0, (
        f"Expected data_write=0 immediately after reset release, got {wr_init}"
    )

    for step in range(4):
        expected_pc = step * 4
        current_pc = int(dut.instr_addr.value)
        assert current_pc == expected_pc, (
            f"Step {step}: expected instr_addr=0x{expected_pc:08X}, got 0x{current_pc:08X}"
        )

        dut.instr_data.value = program[current_pc]
        await Timer(1, unit="ns")

        wr_pre = int(dut.data_write.value)
        assert wr_pre == 0, (
            f"Step {step} (PC=0x{current_pc:08X}): expected data_write=0 before clock edge, got {wr_pre}"
        )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        expected_next_pc = (step + 1) * 4
        next_pc = int(dut.instr_addr.value)
        assert next_pc == expected_next_pc, (
            f"Step {step}: expected instr_addr=0x{expected_next_pc:08X} after rising edge, got 0x{next_pc:08X}"
        )

        dut.instr_data.value = program[next_pc]
        await Timer(1, unit="ns")

        wr_post = int(dut.data_write.value)
        assert wr_post == 0, (
            f"Step {step} (next PC=0x{next_pc:08X}): expected data_write=0 after clock edge, got {wr_post}"
        )

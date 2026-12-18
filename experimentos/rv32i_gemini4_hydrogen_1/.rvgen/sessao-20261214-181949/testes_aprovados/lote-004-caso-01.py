import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_cpu_taken_bne_redirects_pc(dut):
    """Verify a taken BNE redirects instr_addr to pc + B-imm and keeps data_write=0."""
    program = assemble_rv32i(
        "addi x1, x0, 5\nbne x1, x0, target\naddi x0, x0, 0\ntarget: jal x0, target"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, f"Expected instr_addr=0x00000000 during reset, got 0x{pc:08X}"

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Cycle 1: execute support ADDI x1, x0, 5 at 0x00000000
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, f"Expected initial instr_addr=0x00000000, got 0x{pc:08X}"
    dut.instr_data.value = program[pc]
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Cycle 2: execute forward BNE x1, x0, target at 0x00000004 (target at 0x0000000C)
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000004, f"Expected branch instr_addr=0x00000004, got 0x{pc:08X}"
    dut.instr_data.value = program[pc]
    await Timer(1, unit="ns")

    data_write = int(dut.data_write.value)
    assert data_write == 0, f"Expected data_write=0 during BNE, got {data_write}"

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Verify instr_addr jumps directly to 0x0000000C, skipping 0x00000008
    pc = int(dut.instr_addr.value)
    assert pc == 0x0000000C, (
        f"Expected taken BNE target instr_addr=0x0000000C, got 0x{pc:08X}"
    )

    # Verify instr_addr remains stable across the halt loop while data_write stays 0
    for cycle in range(2):
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")
        data_write = int(dut.data_write.value)
        assert data_write == 0, (
            f"Expected data_write=0 at halt loop cycle {cycle}, got {data_write}"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        pc = int(dut.instr_addr.value)
        assert pc == 0x0000000C, (
            f"Expected stable halt instr_addr=0x0000000C on cycle {cycle}, got 0x{pc:08X}"
        )

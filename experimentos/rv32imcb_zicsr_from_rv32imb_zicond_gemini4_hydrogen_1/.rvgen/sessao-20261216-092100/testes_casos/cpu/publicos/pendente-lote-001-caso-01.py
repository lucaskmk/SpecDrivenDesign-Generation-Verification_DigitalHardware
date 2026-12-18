import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_cpu_conditional_branch_next_pc(dut):
    """Verify conditional branch fall-through (+4) when false and labeled jump when true with data_write low."""
    program = assemble_rv32imcb_zicond_zicsr(
        "addi x1, x0, 5\n"
        "addi x2, x0, 9\n"
        "beq x1, x2, target\n"
        "addi x1, x1, 4\n"
        "beq x1, x2, target\n"
        "addi x0, x0, 0\n"
        "target: jal x0, target"
    )
    target_pc = 0x00000018

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, f"Expected instr_addr=0x00000000 during reset, got 0x{pc:08X}"
    assert int(dut.data_write.value) == 0, "Expected data_write=0 during reset"

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # 1. Establish first distinct non-zero operand: addi x1, x0, 5
    pc = int(dut.instr_addr.value)
    dut.instr_data.value = program[pc]
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == pc + 4, (
        f"Expected sequential instr_addr=0x{pc + 4:08X}, got 0x{int(dut.instr_addr.value):08X}"
    )

    # 2. Establish second distinct non-zero operand: addi x2, x0, 9
    pc = int(dut.instr_addr.value)
    dut.instr_data.value = program[pc]
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == pc + 4, (
        f"Expected sequential instr_addr=0x{pc + 4:08X}, got 0x{int(dut.instr_addr.value):08X}"
    )

    # 3. Untaken conditional branch: beq x1, x2, target (5 != 9)
    untaken_pc = int(dut.instr_addr.value)
    dut.instr_data.value = program[untaken_pc]
    await Timer(1, unit="ns")
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write=0 during untaken branch, got {int(dut.data_write.value)}"
    )
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    pc = int(dut.instr_addr.value)
    assert pc == untaken_pc + 4, (
        f"Expected untaken branch fall-through instr_addr=0x{untaken_pc + 4:08X}, got 0x{pc:08X}"
    )

    # 4. Modify x1 so equality holds: addi x1, x1, 4 (x1 becomes 9 == x2)
    dut.instr_data.value = program[pc]
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    next_pc = int(dut.instr_addr.value)
    assert next_pc == pc + 4, (
        f"Expected sequential instr_addr=0x{pc + 4:08X}, got 0x{next_pc:08X}"
    )

    # 5. Taken conditional branch: beq x1, x2, target (9 == 9)
    taken_pc = next_pc
    dut.instr_data.value = program[taken_pc]
    await Timer(1, unit="ns")
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write=0 during taken branch, got {int(dut.data_write.value)}"
    )
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    pc = int(dut.instr_addr.value)
    assert pc == target_pc and pc != taken_pc + 4, (
        f"Expected taken branch target instr_addr=0x{target_pc:08X}, got 0x{pc:08X}"
    )

    # 6. Terminate in unconditional self-loop: target: jal x0, target
    dut.instr_data.value = program[pc]
    await Timer(1, unit="ns")
    assert int(dut.data_write.value) == 0, "Expected data_write=0 during halt loop"
    for step in range(2):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        loop_pc = int(dut.instr_addr.value)
        assert loop_pc == target_pc, (
            f"Expected instr_addr=0x{target_pc:08X} in halt loop (step {step}), got 0x{loop_pc:08X}"
        )
        assert int(dut.data_write.value) == 0, "Expected data_write=0 to remain low in halt loop"

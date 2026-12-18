import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_cpu_compressed_ialign16_pc_plus2_and_halfword_fetch(dut):
    """Verify 16-bit compressed execution, +2 PC increment, and 32-bit fetch at 4k+2."""
    program = assemble_rv32imcb_zicond_zicsr(
        "c.li x8, 21\n"
        "addi x9, x0, 256\n"
        "sw x8, 0(x9)\n"
        "done: jal x0, done"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    pc_reset = int(dut.instr_addr.value)
    dw_reset = int(dut.data_write.value)
    assert pc_reset == 0x00000000, (
        f"Expected instr_addr=0x00000000 during reset, got 0x{pc_reset:08X}"
    )
    assert dw_reset == 0, f"Expected data_write=0 during reset, got {dw_reset}"

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Cycle 1: 16-bit compressed instruction c.li x8, 21 at 0x00000000
    pc_c = int(dut.instr_addr.value)
    assert pc_c == 0x00000000, (
        f"Expected instr_addr=0x00000000 after reset release, got 0x{pc_c:08X}"
    )
    dut.instr_data.value = program[pc_c]
    await Timer(1, unit="ns")
    dw_c = int(dut.data_write.value)
    assert dw_c == 0, f"Expected data_write=0 during c.li, got {dw_c}"

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc_after_c = int(dut.instr_addr.value)
    dw_after_c = int(dut.data_write.value)
    assert pc_after_c == 0x00000002, (
        f"Expected instr_addr=0x00000002 after compressed instruction, "
        f"got 0x{pc_after_c:08X}"
    )
    assert dw_after_c == 0, (
        f"Expected data_write=0 after compressed instruction, got {dw_after_c}"
    )

    # Cycle 2: 32-bit support base-address instruction addi x9, x0, 256 at 0x00000002
    dut.instr_data.value = program[pc_after_c]
    await Timer(1, unit="ns")
    dw_addi = int(dut.data_write.value)
    assert dw_addi == 0, (
        f"Expected data_write=0 during 32-bit addi at 0x00000002, got {dw_addi}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc_after_addi = int(dut.instr_addr.value)
    assert pc_after_addi == 0x00000006, (
        f"Expected instr_addr=0x00000006 after 32-bit instruction at 0x00000002, "
        f"got 0x{pc_after_addi:08X}"
    )

    # Cycle 3: 32-bit support word store sw x8, 0(x9) at 0x00000006
    dut.instr_data.value = program[pc_after_addi]
    await Timer(1, unit="ns")

    dw_store = int(dut.data_write.value)
    width_store = int(dut.data_width.value)
    addr_store = int(dut.data_addr.value)
    wdata_store = int(dut.data_write_data.value)
    assert dw_store == 1, f"Expected data_write=1 during support store, got {dw_store}"
    assert width_store == 0x2, (
        f"Expected data_width=0x2 during support word store, got 0x{width_store:01X}"
    )
    assert addr_store == 0x00000100, (
        f"Expected data_addr=0x00000100 during support store, got 0x{addr_store:08X}"
    )
    assert wdata_store == 0x00000015, (
        f"Expected data_write_data=0x00000015 from compressed c.li, "
        f"got 0x{wdata_store:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Cycle 4+: unconditional self-loop done: jal x0, done at 0x0000000A
    pc_halt = int(dut.instr_addr.value)
    assert pc_halt == 0x0000000A, (
        f"Expected instr_addr=0x0000000A at self-loop, got 0x{pc_halt:08X}"
    )

    dut.instr_data.value = program[pc_halt]
    await Timer(1, unit="ns")
    dw_halt = int(dut.data_write.value)
    assert dw_halt == 0, f"Expected data_write=0 at self-loop, got {dw_halt}"

    for cycle in range(3):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        pc_loop = int(dut.instr_addr.value)
        dw_loop = int(dut.data_write.value)
        assert pc_loop == 0x0000000A, (
            f"Self-loop cycle {cycle}: expected instr_addr=0x0000000A, "
            f"got 0x{pc_loop:08X}"
        )
        assert dw_loop == 0, (
            f"Self-loop cycle {cycle}: expected data_write=0, got {dw_loop}"
        )

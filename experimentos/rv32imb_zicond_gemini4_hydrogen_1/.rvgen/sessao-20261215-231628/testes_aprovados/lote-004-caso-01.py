import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_cpu_jal_control_transfer_and_link(dut):
    """Verify JAL at a non-zero PC jumps to pc + imm_j, suppresses data_write, and links pc + 4."""
    program = assemble_rv32imb_zicond(
        "addi x2, x0, 256\n"
        "jal x1, target\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "target: sw x1, 0(x2)\n"
        "halt: jal x0, halt"
    )

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Initialize all input ports during asynchronous active-high reset
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    pc_reset = int(dut.instr_addr.value)
    assert pc_reset == 0x00000000, (
        f"Expected instr_addr=0x00000000 during reset, got 0x{pc_reset:08X}"
    )
    wr_reset = int(dut.data_write.value)
    assert wr_reset == 0, f"Expected data_write=0 during reset, got {wr_reset}"

    # Release reset and execute setup ADDI at 0x00000000 to establish base address 0x00000100
    dut.rst.value = 0
    dut.instr_data.value = program[0x00000000]
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Execute JAL x1, target at non-zero PC 0x00000004 (target=0x00000010, link=0x00000008)
    pc_jal = int(dut.instr_addr.value)
    assert pc_jal == 0x00000004, (
        f"Expected instr_addr=0x00000004 before JAL, got 0x{pc_jal:08X}"
    )
    dut.instr_data.value = program[0x00000004]
    await Timer(1, unit="ns")

    wr_jal = int(dut.data_write.value)
    assert wr_jal == 0, f"Expected data_write=0 during JAL cycle, got {wr_jal}"

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Verify non-sequential jump directly to target 0x00000010 (not sequential 0x00000008)
    pc_target = int(dut.instr_addr.value)
    assert pc_target == 0x00000010, (
        f"Expected instr_addr=0x00000010 after JAL, got 0x{pc_target:08X}"
    )

    # Execute target store SW x1, 0(x2) to witness saved link value (0x00000008) on data bus
    dut.instr_data.value = program[0x00000010]
    await Timer(1, unit="ns")

    wr_store = int(dut.data_write.value)
    width_store = int(dut.data_width.value)
    addr_store = int(dut.data_addr.value)
    wdata_store = int(dut.data_write_data.value)

    assert wr_store == 1, f"Expected data_write=1 during target SW, got {wr_store}"
    assert width_store == 0x2, (
        f"Expected data_width=0x2 during target SW, got 0x{width_store:X}"
    )
    assert addr_store == 0x00000100, (
        f"Expected data_addr=0x00000100 during target SW, got 0x{addr_store:08X}"
    )
    assert wdata_store == 0x00000008, (
        f"Expected data_write_data=0x00000008 (pc + 4 link value), got 0x{wdata_store:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Advance into halt loop and confirm steady PC with data_write deasserted
    pc_halt = int(dut.instr_addr.value)
    assert pc_halt == 0x00000014, (
        f"Expected instr_addr=0x00000014 at halt loop, got 0x{pc_halt:08X}"
    )
    dut.instr_data.value = program[0x00000014]
    await Timer(1, unit="ns")

    wr_halt = int(dut.data_write.value)
    assert wr_halt == 0, f"Expected data_write=0 at halt loop, got {wr_halt}"

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc_halt_hold = int(dut.instr_addr.value)
    assert pc_halt_hold == 0x00000014, (
        f"Expected halt loop to hold instr_addr=0x00000014, got 0x{pc_halt_hold:08X}"
    )

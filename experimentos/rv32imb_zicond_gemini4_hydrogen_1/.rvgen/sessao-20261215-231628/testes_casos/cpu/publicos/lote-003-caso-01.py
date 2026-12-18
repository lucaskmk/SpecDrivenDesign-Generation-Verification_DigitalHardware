import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_cpu_lw_writeback(dut):
    """Verify LW effective byte address, read bus controls, and writeback to rd."""
    expected_word = 0xCAFEBABE
    expected_lw_addr = 0x000000FC
    expected_sw_addr = 0x00000100

    program = assemble_rv32imb_zicond(
        "addi x1, x0, 256\n"
        "lw x2, -4(x1)\n"
        "sw x2, 0(x1)\n"
        "done: jal x0, done"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    pc_init = int(dut.instr_addr.value)
    assert pc_init == 0x00000000, (
        f"Expected initial instr_addr=0x00000000 after reset, got 0x{pc_init:08X}"
    )

    # Support cycle: execute ADDI to set base address x1 = 0x00000100
    dut.instr_data.value = program[0x00000000]
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Focal cycle: execute LW x2, -4(x1) while supplying expected_word on data_read_data
    pc_lw = int(dut.instr_addr.value)
    assert pc_lw == 0x00000004, (
        f"Expected instr_addr=0x00000004 for LW, got 0x{pc_lw:08X}"
    )
    dut.instr_data.value = program[pc_lw]
    dut.data_read_data.value = expected_word
    await Timer(1, unit="ns")

    lw_write = int(dut.data_write.value)
    assert lw_write == 0, (
        f"Expected data_write=0 during LW, got {lw_write}"
    )
    lw_width = int(dut.data_width.value)
    assert lw_width == 0x2, (
        f"Expected data_width=0x2 during LW, got 0x{lw_width:X}"
    )
    lw_addr = int(dut.data_addr.value)
    assert lw_addr == expected_lw_addr, (
        f"Expected data_addr=0x{expected_lw_addr:08X} during LW, got 0x{lw_addr:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Witness cycle: PC advances by 4 and SW x2, 0(x1) exposes loaded x2 on data_write_data
    pc_sw = int(dut.instr_addr.value)
    assert pc_sw == 0x00000008, (
        f"Expected instr_addr=0x00000008 after LW, got 0x{pc_sw:08X}"
    )
    dut.instr_data.value = program[pc_sw]
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    sw_write = int(dut.data_write.value)
    assert sw_write == 1, (
        f"Expected data_write=1 during witness SW, got {sw_write}"
    )
    sw_width = int(dut.data_width.value)
    assert sw_width == 0x2, (
        f"Expected data_width=0x2 during witness SW, got 0x{sw_width:X}"
    )
    sw_addr = int(dut.data_addr.value)
    assert sw_addr == expected_sw_addr, (
        f"Expected data_addr=0x{expected_sw_addr:08X} during witness SW, got 0x{sw_addr:08X}"
    )
    sw_data = int(dut.data_write_data.value)
    assert sw_data == expected_word, (
        f"Expected data_write_data=0x{expected_word:08X} from loaded rd, got 0x{sw_data:08X}"
    )

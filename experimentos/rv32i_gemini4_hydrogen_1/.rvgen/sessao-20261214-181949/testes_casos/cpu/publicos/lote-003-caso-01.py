import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_cpu_lw_zero_base_writeback(dut):
    """Verify word load from x0 base with positive word-aligned offset writes back data_read_data to rd."""
    expected_word = 0xA55A1234
    expected_addr = 0x00000010

    program = assemble_rv32i(
        "lw x5, 16(x0)\n"
        "sw x5, 0(x0)\n"
        "halt: jal x0, halt"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000000, (
        f"Expected instr_addr=0x00000000 during rst=1, got 0x{int(dut.instr_addr.value):08X}"
    )

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Cycle 1: lw x5, 16(x0) at PC = 0x00000000
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, f"Expected initial PC=0x00000000 after reset release, got 0x{pc:08X}"
    dut.instr_data.value = program[pc]
    dut.data_read_data.value = expected_word
    await Timer(1, unit="ns")

    obs_write = int(dut.data_write.value)
    obs_width = int(dut.data_width.value)
    obs_addr = int(dut.data_addr.value)
    assert obs_write == 0, f"Expected data_write=0 during lw, got {obs_write}"
    assert obs_width == 0x2, f"Expected data_width=0x2 (word) during lw, got 0x{obs_width:X}"
    assert obs_addr == expected_addr, (
        f"Expected data_addr=0x{expected_addr:08X} during lw, got 0x{obs_addr:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000004, f"Expected instr_addr=0x00000004 after lw, got 0x{pc:08X}"

    # Cycle 2: support sw x5, 0(x0) at PC = 0x00000004 to witness committed x5 value
    dut.instr_data.value = program[pc]
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    obs_write_data = int(dut.data_write_data.value)
    assert obs_write_data == expected_word, (
        f"Expected data_write_data=0x{expected_word:08X} from x5, got 0x{obs_write_data:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Cycle 3: enter terminating halt self-loop at PC = 0x00000008
    pc = int(dut.instr_addr.value)
    assert pc == 0x00000008, f"Expected instr_addr=0x00000008 at halt, got 0x{pc:08X}"
    dut.instr_data.value = program[pc]
    await Timer(1, unit="ns")

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000008, (
        f"Expected instr_addr to remain 0x00000008 in halt loop, got 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write=0 in halt loop, got {int(dut.data_write.value)}"
    )

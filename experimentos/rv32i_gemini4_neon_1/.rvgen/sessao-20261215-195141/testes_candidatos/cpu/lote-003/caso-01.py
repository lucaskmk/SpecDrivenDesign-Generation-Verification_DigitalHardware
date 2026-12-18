import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sw_word_store_bus_transaction(dut):
    """Verify SW drives word store bus outputs, advances PC by 0x00000004, and deasserts data_write on trailing no-op."""
    program = assemble_rv32i(
        "sw x0, 16(x0)\n"
        "addi x0, x0, 0"
    )

    expected_sw_pc = 0x00000000
    expected_next_pc = 0x00000004
    expected_data_addr = 0x00000010
    expected_data_width = 0x2
    expected_data_write_data = 0x00000000

    dut.rst.value = 1
    dut.instr_data.value = program[expected_sw_pc]
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())

    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    sw_pc = int(dut.instr_addr.value)
    assert sw_pc == expected_sw_pc, (
        f"Expected instr_addr=0x{expected_sw_pc:08X} after reset release, "
        f"got 0x{sw_pc:08X}"
    )

    dut.instr_data.value = program[sw_pc]
    await Timer(1, unit="ns")

    observed_data_write = int(dut.data_write.value)
    assert observed_data_write == 1, (
        f"Expected data_write=1 during SW before commit, got {observed_data_write}"
    )

    observed_data_width = int(dut.data_width.value)
    assert observed_data_width == expected_data_width, (
        f"Expected data_width=0x{expected_data_width:X} (word) during SW before commit, "
        f"got 0x{observed_data_width:X}"
    )

    observed_data_addr = int(dut.data_addr.value)
    assert observed_data_addr == expected_data_addr, (
        f"Expected data_addr=0x{expected_data_addr:08X} during SW before commit, "
        f"got 0x{observed_data_addr:08X}"
    )
    assert observed_data_addr != sw_pc, (
        f"Expected data_addr=0x{observed_data_addr:08X} to be distinct from "
        f"instr_addr=0x{sw_pc:08X}"
    )

    observed_data_write_data = int(dut.data_write_data.value)
    assert observed_data_write_data == expected_data_write_data, (
        f"Expected data_write_data=0x{expected_data_write_data:08X} during SW before commit, "
        f"got 0x{observed_data_write_data:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    next_pc = int(dut.instr_addr.value)
    assert next_pc == expected_next_pc, (
        f"Expected instr_addr=0x{expected_next_pc:08X} after SW commits, "
        f"got 0x{next_pc:08X}"
    )

    dut.instr_data.value = program[next_pc]
    await Timer(1, unit="ns")

    observed_noop_data_write = int(dut.data_write.value)
    assert observed_noop_data_write == 0, (
        f"Expected data_write=0 during trailing no-op instruction, "
        f"got {observed_noop_data_write}"
    )

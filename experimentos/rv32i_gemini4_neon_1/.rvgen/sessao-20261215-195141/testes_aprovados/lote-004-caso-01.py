import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_addi_commits_nonzero_immediate_to_writable_register(dut):
    """Verify ADDI from x0 commits a non-zero immediate to a writable register."""
    program = assemble_rv32i(
        "addi x5, x0, 165\n"
        "sw x5, 16(x0)"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    expected_addi_pc = 0x00000000
    addi_pc = int(dut.instr_addr.value)
    assert addi_pc == expected_addi_pc, (
        f"Expected instr_addr=0x{expected_addi_pc:08X} after reset release, "
        f"got 0x{addi_pc:08X}"
    )

    dut.instr_data.value = program[addi_pc]
    await Timer(1, unit="ns")

    addi_data_write = int(dut.data_write.value)
    assert addi_data_write == 0, (
        f"Expected data_write=0 during ADDI, got {addi_data_write}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    expected_sw_pc = 0x00000004
    sw_pc = int(dut.instr_addr.value)
    assert sw_pc == expected_sw_pc, (
        f"Expected instr_addr=0x{expected_sw_pc:08X} after ADDI, "
        f"got 0x{sw_pc:08X}"
    )

    dut.instr_data.value = program[sw_pc]
    await Timer(1, unit="ns")

    sw_data_write = int(dut.data_write.value)
    assert sw_data_write == 1, (
        f"Expected data_write=1 during trailing support SW, got {sw_data_write}"
    )

    expected_width = 0x2
    sw_data_width = int(dut.data_width.value)
    assert sw_data_width == expected_width, (
        f"Expected data_width=0x{expected_width:X} during trailing support SW, "
        f"got 0x{sw_data_width:X}"
    )

    expected_addr = 0x00000010
    sw_data_addr = int(dut.data_addr.value)
    assert sw_data_addr == expected_addr, (
        f"Expected data_addr=0x{expected_addr:08X} during trailing support SW, "
        f"got 0x{sw_data_addr:08X}"
    )

    expected_value = 0x000000A5
    sw_data_write_data = int(dut.data_write_data.value)
    assert sw_data_write_data == expected_value, (
        f"Expected data_write_data=0x{expected_value:08X} from committed ADDI result, "
        f"got 0x{sw_data_write_data:08X}"
    )

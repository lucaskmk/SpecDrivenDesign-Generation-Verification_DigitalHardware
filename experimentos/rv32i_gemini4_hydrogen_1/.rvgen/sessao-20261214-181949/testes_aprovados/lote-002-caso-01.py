import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_cpu_addi_writeback_nonzero_rd(dut):
    """Verify ADDI from x0 with a signed immediate updates a non-zero rd without asserting data_write."""
    expected_imm = 0x0000002A
    program = assemble_rv32i(
        "addi x5, x0, 42\n"
        "sw x5, 0(x0)\n"
        "halt: jal x0, halt"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    dut.rst.value = 0

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"Expected instr_addr=0x00000000 after reset release, got 0x{pc:08X}"
    )

    # Cycle 1: execute addi x5, x0, 42
    dut.instr_data.value = program[0x00000000]
    await Timer(1, unit="ns")
    data_write = int(dut.data_write.value)
    assert data_write == 0, (
        f"Expected data_write=0 during ADDI at instr_addr=0x00000000, got {data_write}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000004, (
        f"Expected sequential instr_addr=0x00000004 after ADDI, got 0x{pc:08X}"
    )

    # Cycle 2: support witness sw x5, 0(x0) exposes x5 on data_write_data
    dut.instr_data.value = program[0x00000004]
    await Timer(1, unit="ns")
    data_write = int(dut.data_write.value)
    assert data_write == 1, (
        f"Expected data_write=1 during support SW at instr_addr=0x00000004, got {data_write}"
    )
    write_data = int(dut.data_write_data.value)
    assert write_data == expected_imm, (
        f"Expected data_write_data=0x{expected_imm:08X} from x5, got 0x{write_data:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000008, (
        f"Expected sequential instr_addr=0x00000008 at halt loop, got 0x{pc:08X}"
    )

    # Cycle 3: confirm halt loop stability at 0x00000008
    dut.instr_data.value = program[0x00000008]
    await Timer(1, unit="ns")
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000008, (
        f"Expected instr_addr to remain 0x00000008 in halt loop, got 0x{pc:08X}"
    )

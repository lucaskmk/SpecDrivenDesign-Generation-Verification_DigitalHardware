import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_rvc_sequential_2byte_pc_progression(dut):
    """Verify sequential 2-byte instr_addr progression across 16-bit compressed instructions."""
    program = assemble_rv32imfcb_zicond_zicsr(
        "c.li x8, 1\n"
        "c.addi x9, 2\n"
        "c.slli x10, 1\n"
        "c.srli x11, 1\n"
        "c.srai x12, 1\n"
        "c.andi x13, 7\n"
        "c.lui x14, 1\n"
        "c.addi x15, -1\n"
        "c.li x8, 3\n"
        "c.addi x9, 4"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    observed_dw = int(dut.data_write.value)
    assert observed_pc == 0x00000000, (
        f"Expected instr_addr=0x00000000 during reset, got 0x{observed_pc:08X}"
    )
    assert observed_dw == 0, (
        f"Expected data_write=0 during reset, got {observed_dw}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    observed_dw = int(dut.data_write.value)
    assert observed_pc == 0x00000000, (
        f"Expected instr_addr=0x00000000 after reset release, got 0x{observed_pc:08X}"
    )
    assert observed_dw == 0, (
        f"Expected data_write=0 after reset release, got {observed_dw}"
    )

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    for step in range(1, 9):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        expected_pc = step * 2
        observed_pc = int(dut.instr_addr.value)
        observed_dw = int(dut.data_write.value)

        assert observed_pc == expected_pc, (
            f"Cycle {step}: expected instr_addr=0x{expected_pc:08X}, "
            f"got 0x{observed_pc:08X}"
        )
        assert observed_dw == 0, (
            f"Cycle {step}: expected data_write=0, got {observed_dw}"
        )

        dut.instr_data.value = program[observed_pc]

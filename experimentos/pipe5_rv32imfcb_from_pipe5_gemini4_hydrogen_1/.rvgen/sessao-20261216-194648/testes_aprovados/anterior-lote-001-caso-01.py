import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_cpu_sequential_pc_after_reset_release(dut):
    """Verify sequential 4-byte PC progression and inactive data_write after reset release."""
    program = assemble_rv32imb_zicond(
        """
        addi x1, x0, 1
        addi x2, x0, 2
        addi x3, x0, 3
        xori x4, x1, 4
        ori x5, x2, 8
        andi x6, x3, 7
        """
    )

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000000, (
        f"Expected instr_addr=0x00000000 during reset, got 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write=0 during reset, got {int(dut.data_write.value)}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    observed_dw = int(dut.data_write.value)
    assert observed_pc == 0x00000000, (
        f"Expected initial post-reset instr_addr=0x00000000, got 0x{observed_pc:08X}"
    )
    assert observed_dw == 0, (
        f"Expected data_write=0 at initial post-reset fetch, got {observed_dw}"
    )

    for step in range(1, len(program)):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        expected_pc = step * 4
        observed_pc = int(dut.instr_addr.value)
        observed_dw = int(dut.data_write.value)

        assert observed_pc == expected_pc, (
            f"Cycle {step}: expected instr_addr=0x{expected_pc:08X}, got 0x{observed_pc:08X}"
        )
        assert observed_dw == 0, (
            f"Cycle {step}: expected data_write=0, got {observed_dw}"
        )

        dut.instr_data.value = program[observed_pc]
        await Timer(1, unit="ns")

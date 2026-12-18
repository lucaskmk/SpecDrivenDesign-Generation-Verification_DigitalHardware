import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_addi_sign_extended_immediate_overflow(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        addi x1, x1, -1
        addi x2, x1, -2048
        sw x2, 0(x0)
        halt: jal x0, halt
        """
    )

    memory_words = {0x00000000: 0x00000000}

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0, observed {int(dut.data_write.value)} during reset"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected PC 0x00000000 after reset, observed 0x{int(dut.instr_addr.value):08X}"
    )

    for pc in (0x00000000, 0x00000004, 0x00000008, 0x0000000C):
        dut.instr_data.value = program[pc]
        dut.data_read_data.value = memory_words[0x00000000]
        await Timer(1, unit="ns")

        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == pc, (
            f"expected instruction PC 0x{pc:08X}, observed 0x{observed_pc:08X}"
        )

        if pc == 0x0000000C:
            observed_write = int(dut.data_write.value)
            observed_addr = int(dut.data_addr.value)
            observed_width = int(dut.data_width.value)
            observed_data = int(dut.data_write_data.value)

            assert observed_write == 1, (
                f"expected data_write 1 for focal result store, observed {observed_write}"
            )
            assert observed_addr == 0x00000000, (
                f"expected store address 0x00000000, observed 0x{observed_addr:08X}"
            )
            assert observed_width == 0x2, (
                f"expected word width 0x2, observed 0x{observed_width:X}"
            )
            assert observed_data == 0x7FFFF7FF, (
                f"expected ADDI result 0x7FFFF7FF, observed 0x{observed_data:08X}"
            )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if pc == 0x0000000C:
            memory_words[observed_addr & 0xFFFFFFFC] = observed_data

    observed_memory = memory_words[0x00000000]
    assert observed_memory == 0x7FFFF7FF, (
        f"expected committed word 0x7FFFF7FF, observed 0x{observed_memory:08X}"
    )

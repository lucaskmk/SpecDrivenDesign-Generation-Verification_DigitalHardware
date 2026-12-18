import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sll_shift_by_fourteen_and_store_result(dut):
    program = assemble_rv32i(
        """
        addi x1, x0, 1
        addi x2, x0, 14
        sll x3, x1, x2
        sw x3, 0(x0)
    halt:
        jal x0, halt
        """
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    memory = {}
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0, observed {int(dut.data_write.value)} during reset"
    )
    dut.rst.value = 0

    for expected_pc in (0, 4, 8, 12):
        pc = int(dut.instr_addr.value)
        assert pc == expected_pc, (
            f"expected instruction PC 0x{expected_pc:08X}, observed 0x{pc:08X}"
        )
        assert pc in program, f"expected an assembled instruction at PC 0x{pc:08X}"
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        if expected_pc == 12:
            assert int(dut.data_write.value) == 1, (
                f"expected data_write 1 for the result store, "
                f"observed {int(dut.data_write.value)}"
            )
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)
            assert address == 0, (
                f"expected store address 0x00000000, observed 0x{address:08X}"
            )
            assert width == 0x2, (
                f"expected word width 0x2, observed 0x{width:X}"
            )
            assert write_data == 0x00004000, (
                f"expected store data 0x00004000, observed 0x{write_data:08X}"
            )
        else:
            assert int(dut.data_write.value) == 0, (
                f"expected data_write 0 before the result store, "
                f"observed {int(dut.data_write.value)} at PC 0x{expected_pc:08X}"
            )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if expected_pc == 12:
            for offset in range(4):
                memory[address + offset] = (write_data >> (8 * offset)) & 0xFF
            observed_word = sum(memory.get(offset, 0) << (8 * offset) for offset in range(4))
            assert observed_word == 0x00004000, (
                f"expected committed word 0x00004000, observed 0x{observed_word:08X}"
            )

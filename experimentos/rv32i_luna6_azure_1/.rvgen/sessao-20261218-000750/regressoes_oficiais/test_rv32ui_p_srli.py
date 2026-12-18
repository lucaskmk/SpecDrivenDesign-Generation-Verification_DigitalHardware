import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_srli_sign_bit_shift(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        addi x1, x1, 1
        srli x2, x1, 31
        sw x2, 0(x0)
    halt: jal x0, halt
        """
    )

    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0
    dut.rst.value = 1
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0, (
        f"expected reset PC 0x00000000, observed 0x{observed_pc:08X}"
    )
    observed_write = int(dut.data_write.value)
    assert observed_write == 0, (
        f"expected data_write 0, observed {observed_write}"
    )

    dut.rst.value = 0
    memory_words = {}

    for _ in range(len(program) + 1):
        pc = int(dut.instr_addr.value)
        assert pc in program, f"expected a program instruction at PC 0x{pc:08X}"
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        if int(dut.data_write.value) == 1:
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)

            assert address == 0, (
                f"expected store address 0x00000000, observed 0x{address:08X}"
            )
            assert width == 0x2, (
                f"expected store width 0x2, observed 0x{width:X}"
            )
            assert write_data == 0x00000001, (
                f"expected SRLI result 0x00000001, observed 0x{write_data:08X}"
            )

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")
            memory_words[address & 0xFFFFFFFC] = write_data
            observed_word = memory_words[0]
            assert observed_word == 0x00000001, (
                f"expected committed word 0x00000001, observed 0x{observed_word:08X}"
            )
            return

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert False, "expected the SRLI result to be observed on the final store"

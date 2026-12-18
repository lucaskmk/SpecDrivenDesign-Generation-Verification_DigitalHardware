import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_srai_arithmetic_right_shift(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        addi x1, x1, 1
        srai x2, x1, 31
        sw x2, 0(x0)
    halt: jal x0, halt
        """
    )

    dut.rst.value = 1
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0, f"Expected reset PC 0x00000000, observed 0x{observed_pc:08X}"
    observed_write = int(dut.data_write.value)
    assert observed_write == 0, f"Expected data_write 0, observed {observed_write}"

    dut.rst.value = 0
    await Timer(1, unit="ns")
    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0, f"Expected PC 0x00000000 before execution, observed 0x{observed_pc:08X}"

    store_pc = 12
    memory_words = {}
    store_seen = False

    for _ in range(5):
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        assert pc in program, f"Expected an assembled instruction at PC 0x{pc:08X}"
        dut.instr_data.value = program[pc]
        dut.data_read_data.value = memory_words.get(int(dut.data_addr.value) & 0xFFFFFFFC, 0)
        await Timer(1, unit="ns")

        write_request = int(dut.data_write.value)
        if pc == store_pc:
            assert write_request == 1, f"Expected store request 1 at PC 0x{store_pc:08X}, observed {write_request}"

            observed_addr = int(dut.data_addr.value)
            assert observed_addr == 0, f"Expected store address 0x00000000, observed 0x{observed_addr:08X}"

            observed_width = int(dut.data_width.value)
            assert observed_width == 0x2, f"Expected word width 0x2, observed 0x{observed_width:X}"

            observed_data = int(dut.data_write_data.value)
            assert observed_data == 0xFFFFFFFF, (
                f"Expected SRAI result 0xFFFFFFFF, observed 0x{observed_data:08X}"
            )
            store_seen = True

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if write_request:
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            data = int(dut.data_write_data.value)
            if width == 0x2:
                memory_words[address & 0xFFFFFFFC] = data
            break

    assert store_seen, "Expected the SRAI result to be presented on the final store"
    observed_word = memory_words.get(0, 0)
    assert observed_word == 0xFFFFFFFF, (
        f"Expected committed word 0xFFFFFFFF, observed 0x{observed_word:08X}"
    )

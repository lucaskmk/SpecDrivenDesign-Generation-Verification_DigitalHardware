import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_bltu_unsigned_not_taken(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        lui x2, 0x80000
        addi x2, x2, -1
        bltu x1, x2, fail
        addi x3, x0, 42
        sw x3, 0(x0)
    halt: jal x0, halt
    fail:
        addi x3, x0, 1
        sw x3, 0(x0)
        jal x0, fail
        """
    )

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(2, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"Expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write 0, observed {int(dut.data_write.value)} during reset"
    )
    dut.rst.value = 0

    memory = {}
    observed_store = False

    for _ in range(12):
        pc = int(dut.instr_addr.value)
        assert pc in program, f"Expected a program instruction at PC 0x{pc:08X}"
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        is_store = int(dut.data_write.value) == 1
        if is_store:
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)

            assert address == 0x00000000, (
                f"Expected store address 0x00000000, observed 0x{address:08X}"
            )
            assert width == 0x2, f"Expected word width 0x2, observed 0x{width:X}"
            assert write_data == 0x0000002A, (
                f"Expected store data 0x0000002A, observed 0x{write_data:08X}"
            )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if pc == 0x0000000C:
            next_pc = int(dut.instr_addr.value)
            assert next_pc == 0x00000010, (
                f"Expected BLTU not-taken next PC 0x00000010, observed 0x{next_pc:08X}"
            )

        if is_store:
            byte_count = 1 << width
            for offset in range(byte_count):
                memory[address + offset] = (write_data >> (8 * offset)) & 0xFF
            observed_word = sum(
                memory.get(offset, 0) << (8 * offset) for offset in range(4)
            )
            assert observed_word == 0x0000002A, (
                f"Expected committed word 0x0000002A, observed 0x{observed_word:08X}"
            )
            observed_store = True
            break

    assert observed_store, "Expected the BLTU not-taken path to produce a store"

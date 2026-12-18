import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_slli_shift_14_result(dut):
    program = assemble_rv32i(
        """
        addi x1, x0, 1
        slli x2, x1, 14
        sw x2, 0(x0)
    halt: jal x0, halt
        """
    )

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0, observed {int(dut.data_write.value)}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    memory = {}
    store_seen = False

    for _ in range(len(program)):
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        assert pc in program, f"expected a program instruction at PC 0x{pc:08X}"
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        is_store = int(dut.data_write.value) == 1
        if is_store:
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)

            assert address == 0, (
                f"expected store address 0x00000000, observed 0x{address:08X}"
            )
            assert width == 0x2, f"expected store width 0x2, observed 0x{width:X}"
            assert write_data == 0x00004000, (
                f"expected store data 0x00004000, observed 0x{write_data:08X}"
            )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if is_store:
            byte_count = {0: 1, 1: 2, 2: 4}[width]
            for offset in range(byte_count):
                memory[(address + offset) & 0xFFFFFFFF] = (
                    write_data >> (8 * offset)
                ) & 0xFF
            store_seen = True
            break

    assert store_seen, "expected the program to commit its result store"
    observed_word = sum(memory.get(byte, 0) << (8 * byte) for byte in range(4))
    assert observed_word == 0x00004000, (
        f"expected memory word 0x00004000, observed 0x{observed_word:08X}"
    )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_lw_word_value_reaches_store(dut):
    program = assemble_rv32i(
        """
        addi x1, x0, 0
        lw x3, 0(x1)
        addi x2, x0, 16
        sw x3, 0(x2)
        halt: jal x0, halt
        """
    )

    memory = {
        0x00000000: 0x00FF00FF,
    }

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0x00000000, (
        f"expected reset PC 0x00000000, observed 0x{observed_pc:08X}"
    )
    observed_write = int(dut.data_write.value)
    assert observed_write == 0, (
        f"expected data_write 0, observed {observed_write}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0

    saw_load = False
    saw_store = False

    for _ in range(5):
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        assert pc in program, f"expected a program instruction at PC 0x{pc:08X}"
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        address = int(dut.data_addr.value)
        dut.data_read_data.value = memory.get(address & 0xFFFFFFFC, 0x00000000)
        await Timer(1, unit="ns")

        if pc == 0x00000004:
            saw_load = True
            assert address == 0x00000000, (
                f"expected LW byte address 0x00000000, observed 0x{address:08X}"
            )
            observed_width = int(dut.data_width.value)
            assert observed_width == 0x2, (
                f"expected LW width 0x2, observed 0x{observed_width:X}"
            )
            observed_write = int(dut.data_write.value)
            assert observed_write == 0, (
                f"expected data_write 0 for LW, observed {observed_write}"
            )
            observed_read_word = int(dut.data_read_data.value)
            assert observed_read_word == 0x00FF00FF, (
                f"expected memory word 0x00FF00FF, observed 0x{observed_read_word:08X}"
            )

        store_write = int(dut.data_write.value)
        store_address = address
        store_width = int(dut.data_width.value)
        store_data = int(dut.data_write_data.value)

        if pc == 0x0000000C:
            saw_store = True
            assert store_write == 1, (
                f"expected data_write 1 for SW, observed {store_write}"
            )
            assert store_address == 0x00000010, (
                f"expected SW byte address 0x00000010, observed 0x{store_address:08X}"
            )
            assert store_width == 0x2, (
                f"expected SW width 0x2, observed 0x{store_width:X}"
            )
            assert store_data == 0x00FF00FF, (
                f"expected SW data 0x00FF00FF, observed 0x{store_data:08X}"
            )

        await RisingEdge(dut.clk)

        if store_write == 1:
            memory[store_address & 0xFFFFFFFC] = store_data

        await Timer(1, unit="ns")

    assert saw_load, "expected the program to execute the LW at PC 0x00000004"
    assert saw_store, "expected the program to execute the SW at PC 0x0000000C"
    observed_memory = memory.get(0x00000010, 0x00000000)
    assert observed_memory == 0x00FF00FF, (
        f"expected committed word 0x00FF00FF at 0x00000010, "
        f"observed 0x{observed_memory:08X}"
    )

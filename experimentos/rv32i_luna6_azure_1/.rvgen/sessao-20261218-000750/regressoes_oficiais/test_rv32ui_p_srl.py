import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_srl_shift_by_31_of_high_bit_value(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        addi x1, x1, 1
        addi x2, x0, 31
        srl x3, x1, x2
        sw x3, 0(x0)
        halt: jal x0, halt
        """
    )

    # Initialize every input before observing the DUT.
    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0

    clock = Clock(dut.clk, 10, unit="ns")
    await clock.start()

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected reset PC 0x00000000, observed "
        f"0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0, observed {int(dut.data_write.value)}"
    )
    dut.rst.value = 0

    memory_words = {}
    store_seen = False
    halt_seen = False

    for _ in range(10):
        pc = int(dut.instr_addr.value)
        assert pc in program, (
            f"expected a program instruction at PC 0x{pc:08X}, "
            "but no instruction was assembled there"
        )

        dut.instr_data.value = program[pc]
        dut.data_read_data.value = memory_words.get(pc & 0xFFFFFFFC, 0)
        await Timer(1, unit="ns")

        write = int(dut.data_write.value)
        if write:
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
                f"expected SRL result 0x00000001, observed 0x{write_data:08X}"
            )
            store_seen = True

        await RisingEdge(dut.clk)

        if write:
            memory_words[address & 0xFFFFFFFC] = write_data & 0xFFFFFFFF

        await Timer(1, unit="ns")
        next_pc = int(dut.instr_addr.value)
        if next_pc == pc:
            halt_seen = True
            break

    assert store_seen, "expected the program to store the SRL result"
    assert memory_words.get(0, 0) == 0x00000001, (
        f"expected memory word 0x00000001, "
        f"observed 0x{memory_words.get(0, 0):08X}"
    )
    assert halt_seen, "expected execution to reach the self-loop halt"

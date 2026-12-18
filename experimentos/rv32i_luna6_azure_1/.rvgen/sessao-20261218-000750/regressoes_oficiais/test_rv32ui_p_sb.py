import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_signed_lh_value_reaches_sb(dut):
    program = assemble_rv32i(
        """
        lh x3, 2(x0)
        sb x3, 5(x0)
        halt: jal x0, halt
        """
    )

    # Little-endian memory initially contains 0xEFA01234 at address zero.
    memory = {
        0: 0x34,
        1: 0x12,
        2: 0xA0,
        3: 0xEF,
    }

    def read_word(base):
        return sum((memory.get(base + lane, 0) & 0xFF) << (8 * lane)
                   for lane in range(4))

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0, f"expected reset PC 0x00000000, observed 0x{observed_pc:08X}"
    observed_write = int(dut.data_write.value)
    assert observed_write == 0, f"expected data_write 0, observed {observed_write}"

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    expected_pcs = (0, 4)
    for index, expected_pc in enumerate(expected_pcs):
        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == expected_pc, (
            f"expected instruction PC 0x{expected_pc:08X}, "
            f"observed 0x{observed_pc:08X}"
        )

        dut.instr_data.value = program[expected_pc]
        await Timer(1, unit="ns")

        address = int(dut.data_addr.value)
        word = read_word(address & 0xFFFFFFFC)
        dut.data_read_data.value = word
        await Timer(1, unit="ns")

        if index == 0:
            observed_write = int(dut.data_write.value)
            assert observed_write == 0, (
                f"expected load data_write 0, observed {observed_write}"
            )
            observed_width = int(dut.data_width.value)
            assert observed_width == 0x1, (
                f"expected LH width 0x1, observed 0x{observed_width:X}"
            )
            assert address == 2, (
                f"expected LH byte address 0x00000002, observed 0x{address:08X}"
            )
        else:
            observed_write = int(dut.data_write.value)
            assert observed_write == 1, (
                f"expected SB data_write 1, observed {observed_write}"
            )
            observed_width = int(dut.data_width.value)
            assert observed_width == 0x0, (
                f"expected SB width 0x0, observed 0x{observed_width:X}"
            )
            assert address == 5, (
                f"expected SB byte address 0x00000005, observed 0x{address:08X}"
            )
            observed_data = int(dut.data_write_data.value)
            assert observed_data == 0xFFFFEFA0, (
                f"expected unshifted SB data 0xFFFFEFA0, "
                f"observed 0x{observed_data:08X}"
            )

        store_address = address
        store_data = int(dut.data_write_data.value)
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if index == 1:
            memory[store_address] = store_data & 0xFF
            observed_byte = memory.get(5, 0)
            assert observed_byte == 0xA0, (
                f"expected committed byte 0xA0 at address 0x00000005, "
                f"observed 0x{observed_byte:02X}"
            )

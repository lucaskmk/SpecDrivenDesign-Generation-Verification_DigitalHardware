import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_lui_arithmetic_shift_store_result(dut):
    program = assemble_rv32i(
        """
        lui x1, 0xfffff
        srai x1, x1, 1
        sw x1, 0(x0)
        halt: jal x0, halt
        """
    )

    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0
    dut.rst.value = 1

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0, observed {int(dut.data_write.value)} during reset"
    )

    dut.rst.value = 0
    memory_bytes = {}
    store_count = 0
    expected_result = 0xFFFFF800

    for _ in range(8):
        await Timer(1, unit="ns")
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        write_enable = int(dut.data_write.value)
        if write_enable:
            store_count += 1
            observed_addr = int(dut.data_addr.value)
            observed_width = int(dut.data_width.value)
            observed_data = int(dut.data_write_data.value)

            assert observed_addr == 0x00000000, (
                f"expected store address 0x00000000, observed 0x{observed_addr:08X}"
            )
            assert observed_width == 0x2, (
                f"expected word width 0x2, observed 0x{observed_width:X}"
            )
            assert observed_data == expected_result, (
                f"expected store data 0x{expected_result:08X}, "
                f"observed 0x{observed_data:08X}"
            )

        await RisingEdge(dut.clk)
        if write_enable:
            for lane in range(4):
                memory_bytes[observed_addr + lane] = (observed_data >> (8 * lane)) & 0xFF
            break

    assert store_count == 1, f"expected exactly one focal store, observed {store_count}"
    committed_word = sum(memory_bytes.get(lane, 0) << (8 * lane) for lane in range(4))
    assert committed_word == expected_result, (
        f"expected committed word 0x{expected_result:08X}, observed 0x{committed_word:08X}"
    )

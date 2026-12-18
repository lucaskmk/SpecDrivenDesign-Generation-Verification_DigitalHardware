import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def sltiu_high_bit_unsigned_comparison(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        sltiu x2, x1, 0x7ff
        sw x2, 0(x0)
        halt: jal x0, halt
        """
    )

    dut.rst.value = 1
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08x}"
    )
    assert int(dut.data_write.value) == 0, "expected no write request during reset"

    dut.rst.value = 0
    committed_bytes = {}

    while True:
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        assert pc in program, f"expected a program address, observed 0x{pc:08x}"
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        if pc == 0x00000008:
            observed_write = int(dut.data_write.value)
            observed_addr = int(dut.data_addr.value)
            observed_width = int(dut.data_width.value)
            observed_data = int(dut.data_write_data.value)

            assert observed_write == 1, (
                f"expected data_write 1, observed {observed_write}"
            )
            assert observed_addr == 0x00000000, (
                f"expected store address 0x00000000, observed 0x{observed_addr:08x}"
            )
            assert observed_width == 0x2, (
                f"expected word width 0x2, observed 0x{observed_width:x}"
            )
            assert observed_data == 0x00000000, (
                f"expected SLTIU result 0x00000000, observed 0x{observed_data:08x}"
            )

            await RisingEdge(dut.clk)
            for offset in range(4):
                committed_bytes[observed_addr + offset] = (
                    observed_data >> (8 * offset)
                ) & 0xFF

            committed_word = sum(
                committed_bytes.get(offset, 0) << (8 * offset)
                for offset in range(4)
            )
            assert committed_word == 0x00000000, (
                f"expected committed word 0x00000000, observed 0x{committed_word:08x}"
            )
            break

        await RisingEdge(dut.clk)

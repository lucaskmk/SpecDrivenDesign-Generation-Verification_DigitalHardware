import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sra_arithmetic_shift_sign_extends_to_store(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        addi x1, x1, 1
        addi x2, x0, 31
        sra x3, x1, x2
        sw x3, 0(x0)
    halt: jal x0, halt
        """
    )

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    dut.clk.value = 0

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0, observed {int(dut.data_write.value)} during reset"
    )
    dut.rst.value = 0

    memory_bytes = {}
    expected_pcs = (0, 4, 8, 12, 16)

    for expected_pc in expected_pcs:
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        assert pc == expected_pc, (
            f"expected instruction PC 0x{expected_pc:08X}, observed 0x{pc:08X}"
        )

        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        is_store = expected_pc == 16
        if is_store:
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)
            write_enable = int(dut.data_write.value)

            assert write_enable == 1, (
                f"expected data_write 1 for final store, observed {write_enable}"
            )
            assert address == 0, (
                f"expected store address 0x00000000, observed 0x{address:08X}"
            )
            assert width == 0x2, (
                f"expected word width 0x2, observed 0x{width:X}"
            )
            assert write_data == 0xFFFFFFFF, (
                f"expected SRA result 0xFFFFFFFF, observed 0x{write_data:08X}"
            )

        await RisingEdge(dut.clk)

        if is_store:
            for offset in range(4):
                memory_bytes[address + offset] = (write_data >> (8 * offset)) & 0xFF

            stored_word = sum(
                memory_bytes.get(offset, 0) << (8 * offset)
                for offset in range(4)
            )
            assert stored_word == 0xFFFFFFFF, (
                f"expected committed word 0xFFFFFFFF, observed 0x{stored_word:08X}"
            )
            break

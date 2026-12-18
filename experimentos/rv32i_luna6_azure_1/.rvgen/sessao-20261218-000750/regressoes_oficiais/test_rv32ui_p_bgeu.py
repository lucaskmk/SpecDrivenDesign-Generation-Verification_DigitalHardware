import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_bgeu_unsigned_boundary_not_taken(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        addi x2, x1, -1
        bgeu x2, x1, bad
        addi x3, x0, 1
        jal x0, done
        bad:
        addi x3, x0, 2
        done:
        sw x3, 0(x0)
        halt:
        jal x0, halt
        """
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0

    Clock(dut.clk, 10, unit="ns").start()

    await Timer(2, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, "expected no write request during reset"

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected PC 0x00000000 after reset deassertion, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    committed_word = None

    for _ in range(20):
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        assert pc in program, f"no assembled instruction at fetch address 0x{pc:08X}"

        dut.instr_data.value = program[pc]
        dut.data_read_data.value = 0
        await Timer(1, unit="ns")

        if int(dut.data_write.value) == 1:
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)

            assert address == 0x00000000, (
                f"expected store address 0x00000000, observed 0x{address:08X}"
            )
            assert width == 0x2, f"expected word width 0x2, observed 0x{width:X}"
            assert write_data == 0x00000001, (
                f"expected not-taken-path store data 0x00000001, "
                f"observed 0x{write_data:08X}"
            )

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")
            committed_word = write_data
            break

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert committed_word == 0x00000001, (
        f"expected committed word 0x00000001, "
        f"observed {committed_word!r}"
    )

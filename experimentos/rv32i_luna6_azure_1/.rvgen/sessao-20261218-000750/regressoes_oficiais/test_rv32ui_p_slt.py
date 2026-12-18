import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def signed_slt_negative_against_zero(dut):
    program = assemble_rv32i(
        """
        lui x1, 0x80000
        slt x3, x1, x0
        sw x3, 0(x0)
    halt: jal x0, halt
        """
    )

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start(start_high=False)

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected reset PC 0x00000000, observed "
        f"0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, "expected no write during reset"

    dut.rst.value = 0
    memory = {}

    for _ in range(len(program)):
        pc = int(dut.instr_addr.value)
        assert pc in program, f"expected a program instruction at PC 0x{pc:08X}"
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        is_store = pc == 8
        if is_store:
            assert int(dut.data_write.value) == 1, "expected SLT result store"
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)
            assert address == 0, (
                f"expected store address 0x00000000, observed 0x{address:08X}"
            )
            assert width == 0x2, f"expected word width 0x2, observed 0x{width:X}"
            assert write_data == 1, (
                f"expected signed SLT result 0x00000001, "
                f"observed 0x{write_data:08X}"
            )

        await RisingEdge(dut.clk)

        if is_store:
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)
            byte_count = {0: 1, 1: 2, 2: 4}[width]
            for lane in range(byte_count):
                memory[address + lane] = (write_data >> (8 * lane)) & 0xFF

            stored_word = sum(memory.get(lane, 0) << (8 * lane) for lane in range(4))
            assert stored_word == 1, (
                f"expected committed word 0x00000001, observed 0x{stored_word:08X}"
            )
            return

        await Timer(1, unit="ns")

    assert False, "expected the program to reach its result store"

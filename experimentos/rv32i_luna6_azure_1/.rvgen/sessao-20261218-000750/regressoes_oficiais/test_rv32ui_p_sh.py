import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sh_stores_low_half_of_loaded_word(dut):
    program = assemble_rv32i(
        """
        lui x1, 1
        lw x3, 0(x1)
        sh x3, 4(x1)
        halt: jal x0, halt
        """
    )

    memory = {
        0x1000: 0xA0,
        0x1001: 0x0A,
        0x1002: 0xEF,
        0x1003: 0xBE,
    }

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    dut.clk.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0, observed {int(dut.data_write.value)}"
    )

    expected_pcs = [0x0, 0x4, 0x8]
    for expected_pc in expected_pcs:
        await FallingEdge(dut.clk)
        if expected_pc == 0:
            dut.rst.value = 0

        pc = int(dut.instr_addr.value)
        assert pc == expected_pc, (
            f"expected instruction PC 0x{expected_pc:08X}, observed 0x{pc:08X}"
        )
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        address = int(dut.data_addr.value)
        base = address & 0xFFFFFFFC
        read_word = sum(
            memory.get(base + offset, 0) << (8 * offset)
            for offset in range(4)
        )
        dut.data_read_data.value = read_word
        await Timer(1, unit="ns")

        is_store = int(dut.data_write.value) == 1
        if expected_pc == 0x8:
            assert is_store, "expected the SH instruction to assert data_write"
            assert address == 0x00001004, (
                f"expected SH byte address 0x00001004, observed 0x{address:08X}"
            )
            assert int(dut.data_width.value) == 0x1, (
                f"expected halfword width 0x1, observed 0x{int(dut.data_width.value):X}"
            )
            write_data = int(dut.data_write_data.value)
            assert write_data == 0xBEEF0AA0, (
                f"expected unshifted store data 0xBEEF0AA0, observed 0x{write_data:08X}"
            )
        else:
            assert not is_store, (
                f"expected no store at PC 0x{expected_pc:08X}, observed data_write=1"
            )
            write_data = 0

        await RisingEdge(dut.clk)
        if is_store:
            width_bytes = 2
            for offset in range(width_bytes):
                memory[address + offset] = (write_data >> (8 * offset)) & 0xFF

        await Timer(1, unit="ns")
        next_pc = int(dut.instr_addr.value)
        assert next_pc == expected_pc + 4, (
            f"expected next PC 0x{expected_pc + 4:08X}, observed 0x{next_pc:08X}"
        )

    assert memory[0x1004] == 0xA0, (
        f"expected committed low byte 0xA0 at 0x00001004, observed 0x{memory[0x1004]:02X}"
    )
    assert memory[0x1005] == 0x0A, (
        f"expected committed high byte 0x0A at 0x00001005, observed 0x{memory[0x1005]:02X}"
    )

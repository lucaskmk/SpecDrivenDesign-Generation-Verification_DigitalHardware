import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_lh_upper_halfword_result(dut):
    program = assemble_rv32i(
        """
        addi x1, x0, 256
        lh x2, 4(x1)
        addi x3, x0, 384
        sw x2, 0(x3)
    halt: jal x0, halt
        """
    )

    memory = {0x104: 0x00000FF0}

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0x0 during reset, observed 0x{int(dut.data_write.value):X}"
    )
    dut.rst.value = 0

    for _ in range(5):
        pc = int(dut.instr_addr.value)
        assert pc in program, f"expected a program instruction at the current PC, observed 0x{pc:08X}"
        dut.instr_data.value = program[pc]

        await Timer(1, unit="ns")
        address = int(dut.data_addr.value)
        dut.data_read_data.value = memory.get(address & 0xFFFFFFFC, 0)
        await Timer(1, unit="ns")

        write = int(dut.data_write.value)
        if pc == 0x00000004:
            assert address == 0x00000104, (
                f"expected LH byte address 0x00000104, observed 0x{address:08X}"
            )
            assert int(dut.data_width.value) == 0x1, (
                f"expected LH width 0x1, observed 0x{int(dut.data_width.value):X}"
            )
            assert write == 0, (
                f"expected data_write 0x0 for LH, observed 0x{write:X}"
            )
        elif pc == 0x0000000C:
            assert write == 1, (
                f"expected final SW data_write 0x1, observed 0x{write:X}"
            )
            assert address == 0x00000180, (
                f"expected final SW address 0x00000180, observed 0x{address:08X}"
            )
            assert int(dut.data_width.value) == 0x2, (
                f"expected final SW width 0x2, observed 0x{int(dut.data_width.value):X}"
            )
            assert int(dut.data_write_data.value) == 0x00000FF0, (
                f"expected LH result on store data 0x00000FF0, observed "
                f"0x{int(dut.data_write_data.value):08X}"
            )
        else:
            assert write == 0, (
                f"expected data_write 0x0 at PC 0x{pc:08X}, observed 0x{write:X}"
            )

        store_address = address
        store_width = int(dut.data_width.value)
        store_data = int(dut.data_write_data.value)
        await RisingEdge(dut.clk)

        if write:
            aligned_address = store_address & 0xFFFFFFFC
            old_word = memory.get(aligned_address, 0)
            byte_offset = store_address & 0x3
            if store_width == 0x0:
                mask = 0xFF << (byte_offset * 8)
                memory[aligned_address] = (old_word & ~mask) | (
                    (store_data & 0xFF) << (byte_offset * 8)
                )
            elif store_width == 0x1:
                mask = 0xFFFF << (byte_offset * 8)
                memory[aligned_address] = (old_word & ~mask) | (
                    (store_data & 0xFFFF) << (byte_offset * 8)
                )
            else:
                memory[aligned_address] = store_data & 0xFFFFFFFF

        await Timer(1, unit="ns")

    assert memory.get(0x180, 0) == 0x00000FF0, (
        f"expected final memory word 0x00000FF0, observed "
        f"0x{memory.get(0x180, 0):08X}"
    )
    assert int(dut.instr_addr.value) == 0x00000010, (
        f"expected halt-loop PC 0x00000010, observed 0x{int(dut.instr_addr.value):08X}"
    )

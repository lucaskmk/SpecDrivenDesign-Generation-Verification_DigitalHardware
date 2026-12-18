import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def lhu_upper_halfword_at_offset_two(dut):
    program = assemble_rv32i(
        """
        addi x1, x0, 256
        lhu x2, 2(x1)
        sw x2, 0(x0)
        halt: jal x0, halt
        """
    )

    # The word at 0x100 has 0xFF00 in its upper halfword.
    memory = {0x100: 0xFF000000}

    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    dut.rst.value = 1
    dut.clk.value = 0
    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0, f"reset PC: expected 0x00000000, observed 0x{observed_pc:08X}"
    assert int(dut.data_write.value) == 0, "reset must suppress data writes"

    dut.rst.value = 0

    expected_pcs = (0, 4, 8)
    stores_seen = 0

    for expected_pc in expected_pcs:
        pc = int(dut.instr_addr.value)
        assert pc == expected_pc, (
            f"instruction PC: expected 0x{expected_pc:08X}, observed 0x{pc:08X}"
        )

        dut.instr_data.value = program[pc]
        dut.data_read_data.value = 0
        await Timer(1, unit="ns")

        if pc == 4:
            address = int(dut.data_addr.value)
            assert address == 0x102, (
                f"LHU byte address: expected 0x00000102, observed 0x{address:08X}"
            )
            width = int(dut.data_width.value)
            assert width == 0x1, f"LHU width: expected 0x1, observed 0x{width:X}"
            dut.data_read_data.value = memory[address & 0xFFFFFFFC]
            await Timer(1, unit="ns")

        write = int(dut.data_write.value)
        if pc == 8:
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)
            assert write == 1, f"result store: expected data_write=1, observed {write}"
            assert address == 0, (
                f"result store address: expected 0x00000000, observed 0x{address:08X}"
            )
            assert width == 0x2, f"result store width: expected 0x2, observed 0x{width:X}"
            assert write_data == 0x0000FF00, (
                f"LHU result: expected 0x0000FF00, observed 0x{write_data:08X}"
            )
            stores_seen += 1
        else:
            assert write == 0, f"non-store at PC 0x{pc:08X}: expected data_write=0, observed {write}"

        store_address = int(dut.data_addr.value) if write else 0
        store_width = int(dut.data_width.value) if write else 0
        store_data = int(dut.data_write_data.value) if write else 0

        await RisingEdge(dut.clk)

        if write:
            base = store_address & 0xFFFFFFFC
            old_word = memory.get(base, 0)
            if store_width == 0x0:
                shift = (store_address & 0x3) * 8
                mask = 0xFF << shift
                memory[base] = (old_word & ~mask) | ((store_data & 0xFF) << shift)
            elif store_width == 0x1:
                shift = (store_address & 0x2) * 8
                mask = 0xFFFF << shift
                memory[base] = (old_word & ~mask) | ((store_data & 0xFFFF) << shift)
            else:
                memory[base] = store_data & 0xFFFFFFFF

        await Timer(1, unit="ns")

    assert stores_seen == 1, f"expected exactly one result store, observed {stores_seen}"
    stored_result = memory.get(0, 0)
    assert stored_result == 0x0000FF00, (
        f"committed LHU result: expected 0x0000FF00, observed 0x{stored_result:08X}"
    )

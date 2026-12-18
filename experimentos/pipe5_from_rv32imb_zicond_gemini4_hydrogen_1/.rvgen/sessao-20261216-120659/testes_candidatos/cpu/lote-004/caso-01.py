import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_cpu_lw_hazard_free_word_read_mem_wb(dut):
    """Verify hazard-free LW reads data_read_data into a GPR without asserting data_write."""
    base_addr = 0x00000100
    store_addr = 0x00000104
    expected_word = 0xA5C35A3C
    word_width = 0x2

    program = assemble_rv32imb_zicond(
        "addi x5, x0, 256\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "lw x6, 0(x5)\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "sw x6, 4(x5)\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0\n"
        "addi x0, x0, 0"
    )
    ram = {base_addr: expected_word}

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    load_mem_cycle = 7
    store_mem_cycle = 11

    for cycle in range(store_mem_cycle + 1):
        pc = int(dut.instr_addr.value)
        expected_pc = cycle * 4
        assert pc == expected_pc, (
            f"Cycle {cycle}: expected sequential instr_addr=0x{expected_pc:08X}, "
            f"got 0x{pc:08X}"
        )

        cur_data_addr = int(dut.data_addr.value)
        cur_data_write = int(dut.data_write.value)
        cur_data_width = int(dut.data_width.value)
        cur_data_write_data = int(dut.data_write_data.value)

        if cycle == load_mem_cycle:
            assert cur_data_write == 0, (
                f"Cycle {cycle} (LW MEM): expected data_write=0, "
                f"got {cur_data_write}"
            )
            assert cur_data_addr == base_addr, (
                f"Cycle {cycle} (LW MEM): expected data_addr=0x{base_addr:08X}, "
                f"got 0x{cur_data_addr:08X}"
            )
            assert cur_data_width == word_width, (
                f"Cycle {cycle} (LW MEM): expected data_width=0x{word_width:X}, "
                f"got 0x{cur_data_width:X}"
            )
        elif cycle == store_mem_cycle:
            assert cur_data_write == 1, (
                f"Cycle {cycle} (support SW MEM): expected data_write=1, "
                f"got {cur_data_write}"
            )
            assert cur_data_addr == store_addr, (
                f"Cycle {cycle} (support SW MEM): expected data_addr=0x{store_addr:08X}, "
                f"got 0x{cur_data_addr:08X}"
            )
            assert cur_data_width == word_width, (
                f"Cycle {cycle} (support SW MEM): expected data_width=0x{word_width:X}, "
                f"got 0x{cur_data_width:X}"
            )
            assert cur_data_write_data == expected_word, (
                f"Cycle {cycle} (support SW MEM): expected "
                f"data_write_data=0x{expected_word:08X}, "
                f"got 0x{cur_data_write_data:08X}"
            )
        else:
            assert cur_data_write == 0, (
                f"Cycle {cycle}: expected data_write=0 outside store MEM, "
                f"got {cur_data_write}"
            )

        if cycle < store_mem_cycle:
            dut.instr_data.value = program[pc]
            dut.data_read_data.value = ram.get(cur_data_addr & 0xFFFFFFFC, 0x00000000)
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

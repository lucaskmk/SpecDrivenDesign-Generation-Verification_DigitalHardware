import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_cpu_mem_word_store_bus_transaction(dut):
    """Verify a hazard-free word store drives registered MEM data bus ports for one cycle."""
    program = assemble_rv32imb_zicond(
        """
        addi x1, x0, 256
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x2, x0, 1365
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        sw x2, 12(x1)
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        """
    )
    expected_store_addr = 0x0000010C
    expected_store_data = 0x00000555
    expected_word_width = 0x2
    store_mem_cycle = 13
    total_cycles = 15

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    rst_instr_addr = int(dut.instr_addr.value)
    rst_data_write = int(dut.data_write.value)
    assert rst_instr_addr == 0x00000000, (
        f"Expected instr_addr=0x00000000 during reset, got 0x{rst_instr_addr:08X}"
    )
    assert rst_data_write == 0, (
        f"Expected data_write=0 during reset, got {rst_data_write}"
    )

    dut.rst.value = 0
    dut.instr_data.value = program[0x00000000]
    await Timer(1, unit="ns")

    init_instr_addr = int(dut.instr_addr.value)
    init_data_write = int(dut.data_write.value)
    assert init_instr_addr == 0x00000000, (
        f"Expected initial instr_addr=0x00000000 after reset release, got 0x{init_instr_addr:08X}"
    )
    assert init_data_write == 0, (
        f"Expected data_write=0 immediately after reset release, got {init_data_write}"
    )

    for cycle in range(1, total_cycles + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        expected_pc = (cycle * 4) & 0xFFFFFFFF
        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == expected_pc, (
            f"Cycle {cycle}: expected sequential instr_addr=0x{expected_pc:08X}, "
            f"got 0x{observed_pc:08X}"
        )

        dut.instr_data.value = program[observed_pc]

        observed_write = int(dut.data_write.value)
        if cycle == store_mem_cycle:
            observed_width = int(dut.data_width.value)
            observed_addr = int(dut.data_addr.value)
            observed_wdata = int(dut.data_write_data.value)

            assert observed_write == 1, (
                f"Cycle {cycle} (store MEM stage): expected data_write=1, got {observed_write}"
            )
            assert observed_width == expected_word_width, (
                f"Cycle {cycle} (store MEM stage): expected data_width=0x{expected_word_width:X}, "
                f"got 0x{observed_width:X}"
            )
            assert observed_addr == expected_store_addr, (
                f"Cycle {cycle} (store MEM stage): expected data_addr=0x{expected_store_addr:08X}, "
                f"got 0x{observed_addr:08X}"
            )
            assert observed_wdata == expected_store_data, (
                f"Cycle {cycle} (store MEM stage): expected data_write_data=0x{expected_store_data:08X}, "
                f"got 0x{observed_wdata:08X}"
            )
        else:
            assert observed_write == 0, (
                f"Cycle {cycle}: expected data_write=0 outside store MEM cycle, got {observed_write}"
            )

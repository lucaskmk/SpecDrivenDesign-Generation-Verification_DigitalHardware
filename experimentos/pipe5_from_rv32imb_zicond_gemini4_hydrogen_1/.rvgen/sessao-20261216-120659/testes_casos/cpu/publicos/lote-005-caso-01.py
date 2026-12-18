import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_cpu_ex_mem_to_ex_forwarding_back_to_back(dut):
    """Verify distance-1 EX/MEM-to-EX forwarding across back-to-back dependent instructions without stalling."""
    program = assemble_rv32imb_zicond(
        """
        addi x5, x0, 256
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x1, x0, 291
        addi x2, x1, 1110
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        sw x2, 0(x5)
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        """
    )
    nop_word = program[0x00000004]
    expected_base_addr = 0x00000100
    expected_consumer_result = 0x00000579
    store_mem_cycle = 11

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000000, (
        f"Expected instr_addr=0x00000000 during reset, got 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write=0 during reset, got {int(dut.data_write.value)}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    store_observed = False
    for cycle in range(13):
        expected_pc = (cycle * 4) & 0xFFFFFFFF
        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == expected_pc, (
            f"Cycle {cycle}: expected sequential instr_addr=0x{expected_pc:08X} with no stall, "
            f"got 0x{observed_pc:08X}"
        )

        dut.instr_data.value = program.get(observed_pc, nop_word)
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        observed_write = int(dut.data_write.value)
        if cycle == store_mem_cycle:
            observed_width = int(dut.data_width.value)
            observed_addr = int(dut.data_addr.value)
            observed_wdata = int(dut.data_write_data.value)
            assert observed_write == 1, (
                f"Cycle {cycle} (MEM stage of SW): expected data_write=1, got {observed_write}"
            )
            assert observed_width == 0x2, (
                f"Cycle {cycle} (MEM stage of SW): expected data_width=0x2, got 0x{observed_width:01X}"
            )
            assert observed_addr == expected_base_addr, (
                f"Cycle {cycle} (MEM stage of SW): expected data_addr=0x{expected_base_addr:08X}, "
                f"got 0x{observed_addr:08X}"
            )
            assert observed_wdata == expected_consumer_result, (
                f"Cycle {cycle} (MEM stage of SW): expected data_write_data=0x{expected_consumer_result:08X} "
                f"from EX/MEM-to-EX forwarding, got 0x{observed_wdata:08X}"
            )
            store_observed = True
        else:
            assert observed_write == 0, (
                f"Cycle {cycle}: expected data_write=0 outside support store MEM cycle, "
                f"got {observed_write}"
            )

    final_pc = int(dut.instr_addr.value)
    assert final_pc == 0x00000034, (
        f"Expected final instr_addr=0x00000034 after 13 stall-free fetches, got 0x{final_pc:08X}"
    )
    assert store_observed, "Expected support word store cycle was not observed on data bus"

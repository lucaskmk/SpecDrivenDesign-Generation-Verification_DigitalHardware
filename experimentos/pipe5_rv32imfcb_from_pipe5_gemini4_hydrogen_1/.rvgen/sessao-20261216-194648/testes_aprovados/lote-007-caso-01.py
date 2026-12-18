import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_integer_load_use_hazard_stall(dut):
    """Verify 1-cycle integer load-use hazard stall between LW and an immediate ADDI consumer."""
    program = assemble_rv32imfcb_zicond_zicsr(
        """
        addi x3, x0, 256
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        lw x5, 4(x3)
        addi x6, x5, 291
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        sw x6, 8(x3)
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        """
    )

    loaded_word = 0x12345670
    expected_result = 0x12345793
    load_addr = 0x00000104
    store_addr = 0x00000108
    ram = {load_addr: loaded_word}

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    rst_pc = int(dut.instr_addr.value)
    rst_dw = int(dut.data_write.value)
    assert rst_pc == 0x00000000, (
        f"Expected instr_addr=0x00000000 while rst=1, got 0x{rst_pc:08X}"
    )
    assert rst_dw == 0, f"Expected data_write=0 while rst=1, got {rst_dw}"

    dut.rst.value = 0
    await Timer(1, unit="ns")

    pc0 = int(dut.instr_addr.value)
    dw0 = int(dut.data_write.value)
    assert pc0 == 0x00000000, (
        f"Expected instr_addr=0x00000000 after reset release, got 0x{pc0:08X}"
    )
    assert dw0 == 0, f"Expected data_write=0 after reset release, got {dw0}"

    dut.instr_data.value = program[pc0]
    dut.data_read_data.value = ram.get(int(dut.data_addr.value) & 0xFFFFFFFC, 0x00000000)
    await Timer(1, unit="ns")

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    expected_pcs = [
        0x00000004,
        0x00000008,
        0x0000000C,
        0x00000010,
        0x00000014,
        0x00000018,
        0x00000018,
        0x0000001C,
        0x00000020,
        0x00000024,
        0x00000028,
        0x0000002C,
        0x00000030,
        0x00000034,
    ]

    store_observed = False

    for cycle, exp_pc in enumerate(expected_pcs, start=1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        pc = int(dut.instr_addr.value)
        dw = int(dut.data_write.value)
        dwidth = int(dut.data_width.value)
        daddr = int(dut.data_addr.value)
        dwdata = int(dut.data_write_data.value)

        assert pc == exp_pc, (
            f"Cycle {cycle}: expected instr_addr=0x{exp_pc:08X}, got 0x{pc:08X}"
        )

        if cycle == 13:
            assert dw == 1, f"Cycle {cycle}: expected data_write=1 during sw, got {dw}"
            assert dwidth == 0x2, (
                f"Cycle {cycle}: expected data_width=0x2 during sw, got 0x{dwidth:X}"
            )
            assert daddr == store_addr, (
                f"Cycle {cycle}: expected data_addr=0x{store_addr:08X}, got 0x{daddr:08X}"
            )
            assert dwdata == expected_result, (
                f"Cycle {cycle}: expected data_write_data=0x{expected_result:08X}, "
                f"got 0x{dwdata:08X}"
            )
            store_observed = True
            ram[daddr & 0xFFFFFFFC] = dwdata
        else:
            assert dw == 0, f"Cycle {cycle}: expected data_write=0, got {dw}"

        dut.instr_data.value = program[pc]
        dut.data_read_data.value = ram.get(daddr & 0xFFFFFFFC, 0x00000000)

    assert store_observed, "Expected support word store was never observed"

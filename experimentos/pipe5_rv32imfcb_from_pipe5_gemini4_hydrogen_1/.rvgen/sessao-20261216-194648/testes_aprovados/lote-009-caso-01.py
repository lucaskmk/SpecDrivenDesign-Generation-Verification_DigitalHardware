import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_cpu_jal_redirect_flushes_shadow_slots(dut):
    """Verify EX-stage JAL redirects PC to target and flushes both shadow-slot stores."""
    program = assemble_rv32imfcb_zicond_zicsr(
        """
        addi x1, x0, 256
        addi x2, x0, 42
        addi x3, x0, 85
        addi x0, x0, 0
        addi x0, x0, 0
        jal x0, target
        sw x3, 0(x1)
        sw x3, 4(x1)
        sw x3, 8(x1)
        target: sw x2, 16(x1)
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        """
    )
    nop_word = program[0x0000000C]

    # Drive all input ports before asynchronous reset and start the single clock.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program.get(0x00000000, nop_word)
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    rst_pc = int(dut.instr_addr.value)
    rst_dw = int(dut.data_write.value)
    assert rst_pc == 0x00000000, (
        f"Expected instr_addr=0x00000000 during reset, got 0x{rst_pc:08X}"
    )
    assert rst_dw == 0, f"Expected data_write=0 during reset, got {rst_dw}"

    dut.rst.value = 0
    await Timer(1, unit="ns")

    pc_trace = []
    write_events = []

    # Cycle 0 observation before the first rising clock edge.
    pc = int(dut.instr_addr.value)
    dut.instr_data.value = program.get(pc, nop_word)
    pc_trace.append(pc)
    dw = int(dut.data_write.value)
    assert dw == 0, f"Expected data_write=0 at cycle 0, got {dw}"

    # Step cycles 1..12 across setup, JAL EX redirect, flushed shadow slots, and target store MEM.
    for cycle in range(1, 13):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        pc = int(dut.instr_addr.value)
        dw = int(dut.data_write.value)
        da = int(dut.data_addr.value)
        dwidth = int(dut.data_width.value)
        dwdata = int(dut.data_write_data.value)

        pc_trace.append(pc)
        if dw == 1:
            write_events.append((cycle, da, dwidth, dwdata))

        dut.instr_data.value = program.get(pc, nop_word)

    expected_pcs = [
        0x00000000,
        0x00000004,
        0x00000008,
        0x0000000C,
        0x00000010,
        0x00000014,
        0x00000018,
        0x0000001C,
        0x00000024,
        0x00000028,
        0x0000002C,
        0x00000030,
        0x00000034,
    ]
    expected_str = ", ".join(f"0x{addr:08X}" for addr in expected_pcs)
    observed_str = ", ".join(f"0x{addr:08X}" for addr in pc_trace)
    assert pc_trace == expected_pcs, (
        f"Expected instr_addr sequence [{expected_str}], got [{observed_str}]"
    )
    assert 0x00000020 not in pc_trace, (
        "Skipped instruction at 0x00000020 was unexpectedly fetched after JAL redirect"
    )

    assert len(write_events) == 1, (
        f"Expected exactly 1 store transaction (target sw), observed {len(write_events)}: {write_events}"
    )
    obs_cycle, obs_addr, obs_width, obs_data = write_events[0]
    assert obs_cycle == 11, (
        f"Expected target store in MEM at cycle 11 (shadow stores at cycles 9-10 must be flushed), "
        f"got cycle {obs_cycle}"
    )
    assert obs_addr == 0x00000110, (
        f"Expected data_addr=0x00000110 for target store, got 0x{obs_addr:08X}"
    )
    assert obs_width == 0x2, (
        f"Expected data_width=0x2 for target word store, got 0x{obs_width:X}"
    )
    assert obs_data == 0x0000002A, (
        f"Expected data_write_data=0x0000002A for target store, got 0x{obs_data:08X}"
    )

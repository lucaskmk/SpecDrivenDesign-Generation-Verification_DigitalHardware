import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_flush_clears_entry_when_capture_disabled(dut):
    assembled = assemble_rv32imb_zicond("addi x0, x0, 0")
    if isinstance(assembled, int):
        nop = assembled
    elif isinstance(assembled, (bytes, bytearray)):
        nop = int.from_bytes(assembled[:4], byteorder="little")
    else:
        nop = assembled[0]
        if isinstance(nop, (bytes, bytearray)):
            nop = int.from_bytes(nop[:4], byteorder="little")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.enable.value = 0
    dut.flush.value = 0
    dut.pc_in.value = 0x13579BDF
    dut.instr_in.value = nop

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(2, unit="ns")
    dut.rst.value = 0
    dut.enable.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = (
        int(dut.pc_out.value),
        int(dut.instr_out.value),
        int(dut.valid_out.value),
    )
    expected = (0x13579BDF, nop, 1)
    assert observed == expected, (
        f"Expected captured valid entry "
        f"(0x{expected[0]:08X}, 0x{expected[1]:08X}, {expected[2]}), "
        f"observed (0x{observed[0]:08X}, 0x{observed[1]:08X}, {observed[2]})"
    )

    dut.enable.value = 0
    dut.flush.value = 1
    dut.pc_in.value = 0x2468ACE0
    dut.instr_in.value = nop

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = (
        int(dut.pc_out.value),
        int(dut.instr_out.value),
        int(dut.valid_out.value),
    )
    expected = (0x00000000, 0x00000013, 0)
    assert observed == expected, (
        f"Expected flush-cleared entry "
        f"(0x{expected[0]:08X}, 0x{expected[1]:08X}, {expected[2]}), "
        f"observed (0x{observed[0]:08X}, 0x{observed[1]:08X}, {observed[2]})"
    )

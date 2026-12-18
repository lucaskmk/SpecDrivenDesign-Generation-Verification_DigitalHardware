import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_enabled_capture_routes_pc(dut):
    assembled = assemble_rv32imb_zicond("addi x0, x0, 0")
    if isinstance(assembled, int):
        nop = assembled
    elif isinstance(assembled, (bytes, bytearray)):
        nop = int.from_bytes(assembled[:4], byteorder="little")
    else:
        first = assembled[0]
        if isinstance(first, int):
            nop = first
        else:
            nop = int.from_bytes(first[:4], byteorder="little")

    async def rising_edge():
        dut.clk.value = 1
        await Timer(1, unit="ns")
        dut.clk.value = 0
        await Timer(1, unit="ns")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.enable.value = 0
    dut.flush.value = 0
    dut.pc_in.value = 0x13579BDF
    dut.instr_in.value = nop

    # Establish a known cleared entry using asynchronous reset.
    await Timer(1, unit="ns")
    assert (
        int(dut.pc_out.value),
        int(dut.instr_out.value),
        int(dut.valid_out.value),
    ) == (0x00000000, 0x00000013, 0), (
        "Expected cleared entry (0x00000000, 0x00000013, 0)"
    )

    # Deasserting reset alone preserves the cleared entry.
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert (
        int(dut.pc_out.value),
        int(dut.instr_out.value),
        int(dut.valid_out.value),
    ) == (0x00000000, 0x00000013, 0), (
        "Expected cleared entry after reset deassertion "
        "(0x00000000, 0x00000013, 0)"
    )

    # Capture a distinguishable PC with enable asserted.
    dut.enable.value = 1
    await rising_edge()
    assert int(dut.pc_out.value) == 0x13579BDF, (
        "Expected pc_out 0x13579BDF, "
        f"observed 0x{int(dut.pc_out.value):08X}"
    )
    assert int(dut.valid_out.value) == 1, (
        f"Expected valid_out 0x1, observed 0x{int(dut.valid_out.value):X}"
    )

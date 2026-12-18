import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


def _instruction_word(assembled):
    if isinstance(assembled, int):
        return assembled & 0xFFFFFFFF
    if isinstance(assembled, (bytes, bytearray)):
        return int.from_bytes(assembled[:4], byteorder="little")
    if isinstance(assembled, str):
        return int(assembled, 0) & 0xFFFFFFFF
    return int(assembled[0]) & 0xFFFFFFFF


@cocotb.test()
async def test_enabled_capture_routes_instruction(dut):
    instruction = _instruction_word(
        assemble_rv32imb_zicond("addi x5, x0, 37")
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.enable.value = 0
    dut.flush.value = 0
    dut.pc_in.value = 0x13579BDF
    dut.instr_in.value = instruction

    await Timer(1, unit="ns")
    assert (
        int(dut.pc_out.value),
        int(dut.instr_out.value),
        int(dut.valid_out.value),
    ) == (0x00000000, 0x00000013, 0), (
        "Expected reset entry (0x00000000, 0x00000013, 0)"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert (
        int(dut.pc_out.value),
        int(dut.instr_out.value),
        int(dut.valid_out.value),
    ) == (0x00000000, 0x00000013, 0), (
        "Expected deasserting reset to preserve entry "
        "(0x00000000, 0x00000013, 0)"
    )

    dut.enable.value = 1
    await Timer(5, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")

    assert int(dut.instr_out.value) == instruction, (
        f"Expected instr_out 0x{instruction:08X}, "
        f"observed 0x{int(dut.instr_out.value):08X}"
    )
    assert int(dut.valid_out.value) == 1, (
        f"Expected valid_out 0x1, observed 0x{int(dut.valid_out.value):X}"
    )
    assert int(dut.pc_out.value) == 0x13579BDF, (
        f"Expected support PC 0x13579BDF, "
        f"observed 0x{int(dut.pc_out.value):08X}"
    )

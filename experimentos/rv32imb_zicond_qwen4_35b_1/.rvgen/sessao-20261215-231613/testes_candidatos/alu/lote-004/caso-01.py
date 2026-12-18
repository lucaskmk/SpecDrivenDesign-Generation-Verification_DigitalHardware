import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_auipc(dut):
    """AUIPC: result = pc + b (mod 2^32), not merely b and not merely a."""
    # Drive every declared input port to a known value.
    # a, funct3, and funct7 are set to values that would be observable
    # if the AUIPC path incorrectly consumed them.
    dut.a.value = 0xDEADBEEF
    dut.b.value = 0x0000F000
    dut.pc.value = 0x00010000
    dut.opcode.value = 0x17  # AUIPC
    dut.funct3.value = 0x7
    dut.funct7.value = 0x7F
    # alu is fully combinational; let the outputs settle.
    await Timer(1, unit="ns")
    expected = (0x00010000 + 0x0000F000) & 0xFFFFFFFF
    got = int(dut.result.value)
    assert got == expected, (
        f"AUIPC: expected 0x{expected:08X}, got 0x{got:08X}"
    )
    # The result must not be merely b (LUI pass-through) and not merely a.
    assert got != 0x0000F000, (
        f"AUIPC result must not equal b alone (0x0000F000), got 0x{got:08X}"
    )
    assert got != 0xDEADBEEF, (
        f"AUIPC result must not equal a alone (0xDEADBEEF), got 0x{got:08X}"
    )

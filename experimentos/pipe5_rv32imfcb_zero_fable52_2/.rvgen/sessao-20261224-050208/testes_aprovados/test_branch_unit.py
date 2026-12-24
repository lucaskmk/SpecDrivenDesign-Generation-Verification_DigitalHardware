import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_link_uncompressed_is_pc_plus_4(dut):
    """Smoke test: link = pc + 4 when is_compressed = '0' (pure combinational)."""
    # Drive every input to a known value (base vector, no control class asserted)
    dut.pc.value = 0x00001000
    dut.imm.value = 0x00000124
    dut.rs1_data.value = 0x00020007
    dut.rs2_data.value = 0x00300000
    dut.funct3.value = 0x0
    dut.is_branch.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.is_compressed.value = 0

    # Combinational settle time, no clock involved
    await Timer(1, unit="ns")

    expected = 0x00001004
    observed = int(dut.link.value)
    assert observed == expected, (
        f"link mismatch: expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

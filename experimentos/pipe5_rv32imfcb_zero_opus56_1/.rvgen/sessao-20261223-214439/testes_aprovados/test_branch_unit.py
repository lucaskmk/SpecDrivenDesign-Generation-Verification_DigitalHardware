import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_jalr_target(dut):
    """Smoke test: a JALR selects rs1_data + imm with only bit 0 cleared."""
    dut.valid.value = 1
    dut.is_branch.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 1
    dut.is_compressed.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = 0x00001000
    dut.imm.value = 0x00000234
    dut.rs1_data.value = 0x00020001
    dut.rs2_data.value = 0x00400000

    await Timer(1, unit="ns")

    expected = 0x00020234
    observed = int(dut.target.value)
    assert observed == expected, (
        f"JALR target: expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

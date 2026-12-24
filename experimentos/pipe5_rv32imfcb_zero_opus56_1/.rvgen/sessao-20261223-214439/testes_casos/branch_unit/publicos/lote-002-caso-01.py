import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_link_increment_selection(dut):
    """is_compressed alone selects link = pc + 4 (deasserted) or pc + 2 (asserted)."""
    pc = 0x00001000

    # Valid JAL context with every input driven to a known value.
    dut.valid.value = 1
    dut.is_branch.value = 0
    dut.is_jal.value = 1
    dut.is_jalr.value = 0
    dut.is_compressed.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = pc
    dut.imm.value = 0x00000234
    dut.rs1_data.value = 0x00020001
    dut.rs2_data.value = 0x00400000

    await Timer(1, unit="ns")

    expected = (pc + 4) & 0xFFFFFFFF
    observed = int(dut.link.value)
    assert observed == expected, (
        f"link with is_compressed=0: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )

    # Change only is_compressed; all other inputs keep their values.
    dut.is_compressed.value = 1

    await Timer(1, unit="ns")

    expected = (pc + 2) & 0xFFFFFFFF
    observed = int(dut.link.value)
    assert observed == expected, (
        f"link with is_compressed=1: expected 0x{expected:08X}, "
        f"observed 0x{observed:08X}"
    )

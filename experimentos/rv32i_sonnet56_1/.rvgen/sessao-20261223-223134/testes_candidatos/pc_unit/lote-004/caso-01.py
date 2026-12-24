import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def jalr_clears_target_bit0_only_after_addition(dut):
    """Odd base plus odd immediate: the carry into bit 1 must survive masking."""
    base = 0x00002001
    offset = 0x00000001
    expected_pc = 0x00002002

    dut.clk.value = 0
    dut.rst.value = 0
    dut.is_branch.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.funct3.value = 0x0
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.imm.value = 0x00000000
    await Timer(1, unit="ns")

    # Support step: reset to a known PC, then release while clk is low.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Focal transaction: one register-relative jump.
    dut.is_jalr.value = 1
    dut.rs1_data.value = base
    dut.imm.value = offset
    await Timer(4, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed_pc = int(dut.pc.value)
    observed_pc_plus4 = int(dut.pc_plus4.value)

    assert observed_pc == expected_pc, (
        f"pc after jalr with rs1_data=0x{base:08X}, imm=0x{offset:08X}: "
        f"expected 0x{expected_pc:08X}, observed 0x{observed_pc:08X}"
    )
    expected_pc_plus4 = (observed_pc + 4) & 0xFFFFFFFF
    assert observed_pc_plus4 == expected_pc_plus4, (
        f"pc_plus4 after jalr: expected 0x{expected_pc_plus4:08X}, "
        f"observed 0x{observed_pc_plus4:08X}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def no_control_transfer_class_is_not_taken(dut):
    """With all class flags deasserted, the unit does not signal a taken transfer."""
    # Same context as the direct-jump taken witness, with the jump class removed
    dut.is_branch.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = 0x00001000
    dut.imm.value = 0x00000010
    dut.rs1_val.value = 0x00000000
    dut.rs2_val.value = 0x00000000
    dut.is_compressed.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.taken.value)
    assert observed == 0, (
        f"taken with no control-transfer class: expected 0x0, got 0x{observed:X}"
    )

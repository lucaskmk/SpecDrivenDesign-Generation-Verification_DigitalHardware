import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def direct_jump_asserts_taken(dut):
    """A direct unconditional jump asserts taken even if BEQ would be false."""
    dut.is_branch.value = 0
    dut.is_jal.value = 1
    dut.is_jalr.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = 0x00001000
    dut.imm.value = 0x00000010
    dut.rs1_val.value = 0x00000005
    dut.rs2_val.value = 0x00000006
    dut.is_compressed.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.taken.value)
    assert observed == 1, (
        "taken: expected 1 for a direct jump "
        "(is_jal=1, funct3=0x0, rs1_val=0x00000005, rs2_val=0x00000006), "
        f"got {observed}"
    )

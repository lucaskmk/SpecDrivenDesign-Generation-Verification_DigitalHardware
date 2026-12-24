import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_jal_redirect_follows_valid(dut):
    """For an unconditional JAL, redirect is asserted only while valid is asserted."""
    # Uncompressed JAL context: only the JAL class input is asserted.
    dut.valid.value = 1
    dut.is_branch.value = 0
    dut.is_jal.value = 1
    dut.is_jalr.value = 0
    dut.is_compressed.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = 0x00001000
    dut.imm.value = 0x00000234
    dut.rs1_data.value = 0x00020001
    dut.rs2_data.value = 0x00400000

    await Timer(1, unit="ns")

    observed = int(dut.redirect.value)
    assert observed == 1, (
        f"JAL with valid=1: expected redirect=1, observed redirect={observed}"
    )

    # Change only valid; every other input keeps its value.
    dut.valid.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.redirect.value)
    assert observed == 0, (
        f"JAL with valid=0: expected redirect=0, observed redirect={observed}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_beq_single_bit_mismatch_not_taken(dut):
    """Verify BEQ outputs branch_taken=0 for any single-bit mismatch across 32 bits."""
    rs1_val = 0x55AA33CC
    dut.branch_op.value = 0x0
    dut.is_branch.value = 1

    for bit_pos in range(32):
        rs2_val = rs1_val ^ (1 << bit_pos)
        dut.rs1_data.value = rs1_val
        dut.rs2_data.value = rs2_val

        await Timer(1, unit="ns")

        observed = int(dut.branch_taken.value)
        assert observed == 0, (
            f"Expected branch_taken=0 for BEQ (branch_op=0x0, is_branch=1) "
            f"with single-bit mismatch at bit {bit_pos} "
            f"(rs1_data=0x{rs1_val:08X}, rs2_data=0x{rs2_val:08X}), got {observed}"
        )

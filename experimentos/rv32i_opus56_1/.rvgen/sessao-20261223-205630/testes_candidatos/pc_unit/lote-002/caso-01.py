import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_sequential_advance_by_four_per_rising_edge(dut):
    """With all selection controls inactive, each rising edge adds 4 to pc."""
    imm = 0x00000040
    jalr_sum = 0x00000200
    edge_count = 4

    def check_pc(expected, context):
        observed = int(dut.pc.value)
        assert observed == expected, (
            f"{context} (is_jalr=0, is_jal=0, branch_taken=0, "
            f"imm=0x{imm:08X}, jalr_sum=0x{jalr_sum:08X}): "
            f"expected pc=0x{expected:08X}, observed pc=0x{observed:08X}"
        )
        return observed

    # Define every input while clk is low and reset is asserted.
    # The target and JALR sources differ from pc + 4 at every step.
    dut.clk.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = imm
    dut.jalr_sum.value = jalr_sum
    dut.rst.value = 1
    await Timer(5, unit="ns")
    check_pc(0x00000000, "during reset")

    # Release reset while clk is stable low, away from any rising edge.
    dut.rst.value = 0
    await Timer(5, unit="ns")
    previous_pc = check_pc(
        0x00000000, "after reset release, before the first rising edge"
    )

    for edge in range(1, edge_count + 1):
        # Rising edge: pc must advance by exactly four.
        dut.clk.value = 1
        await Timer(1, unit="ns")
        current_pc = check_pc(
            (previous_pc + 0x4) & 0xFFFFFFFF,
            f"after rising edge {edge} from pc=0x{previous_pc:08X}",
        )
        await Timer(4, unit="ns")

        # Falling edge: pc must keep the value set by the rising edge.
        dut.clk.value = 0
        await Timer(1, unit="ns")
        check_pc(current_pc, f"after the falling edge following rising edge {edge}")
        await Timer(4, unit="ns")

        previous_pc = current_pc

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_is_branch_low_gates_true_beq_condition(dut):
    """Gating: BEQ with equal operands but is_branch = 0 gives taken = 0."""
    rs1_data = 0xA5A5A5A5
    rs2_data = 0xA5A5A5A5
    funct3 = 0x0
    is_branch = 0

    # Reference model, computed independently of the DUT.
    condition_holds = rs1_data == rs2_data
    assert condition_holds, (
        f"stimulus error: BEQ condition must hold, rs1_data=0x{rs1_data:08X}, "
        f"rs2_data=0x{rs2_data:08X}"
    )
    expected = 1 if (is_branch == 1 and condition_holds) else 0

    # Drive every input port to a fully defined value.
    dut.rs1_data.value = rs1_data
    dut.rs2_data.value = rs2_data
    dut.funct3.value = funct3
    dut.is_branch.value = is_branch

    # Purely combinational: wait a non-zero settle time before sampling.
    await Timer(1, unit="ns")

    observed = str(dut.taken.value)

    assert observed == str(expected), (
        f"branch_unit taken mismatch (is_branch gating): "
        f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}, "
        f"funct3=0x{funct3:X}, is_branch={is_branch}, "
        f"expected={expected}, observed={observed}"
    )

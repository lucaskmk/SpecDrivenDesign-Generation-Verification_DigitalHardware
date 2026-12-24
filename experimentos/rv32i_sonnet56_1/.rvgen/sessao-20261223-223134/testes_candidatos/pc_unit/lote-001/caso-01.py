import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def check_pc(dut, expected_pc, context):
    """Check pc and its combinational pc + 4 companion."""
    expected_plus4 = (expected_pc + 4) & 0xFFFFFFFF
    observed_pc = int(dut.pc.value)
    observed_plus4 = int(dut.pc_plus4.value)
    assert observed_pc == expected_pc, (
        f"pc {context}: expected 0x{expected_pc:08X}, "
        f"observed 0x{observed_pc:08X}"
    )
    assert observed_plus4 == expected_plus4, (
        f"pc_plus4 {context}: expected 0x{expected_plus4:08X}, "
        f"observed 0x{observed_plus4:08X}"
    )


@cocotb.test()
async def sequential_next_pc_advances_by_one_word(dut):
    """With no control source selected, each rising edge adds 4 to the PC."""
    # Drive every input to a known value. All next-PC sources stay inactive;
    # the data inputs are non-zero so a wrongly chosen target would be visible.
    dut.rst.value = 1
    dut.is_branch.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.funct3.value = 0x0
    dut.rs1_data.value = 0x00002001
    dut.rs2_data.value = 0x00002001
    dut.imm.value = 0x00000040

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset while clk is low, away from any rising edge.
    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_pc(dut, 0x00000000, "during reset")

    dut.rst.value = 0
    await Timer(1, unit="ns")
    check_pc(dut, 0x00000000, "after reset release, before any rising edge")

    # Consecutive updates show that each step builds on the previous PC.
    for step, expected_pc in enumerate(
        (0x00000004, 0x00000008, 0x0000000C, 0x00000010), start=1
    ):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        check_pc(dut, expected_pc, f"after sequential edge {step}")

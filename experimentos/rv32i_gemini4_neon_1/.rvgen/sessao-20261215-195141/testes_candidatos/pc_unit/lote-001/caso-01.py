import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def _assert_pc_state(dut, expected_pc: int, context: str) -> None:
    expected_pc_plus4 = (expected_pc + 0x00000004) & 0xFFFFFFFF
    observed_pc = int(dut.pc.value)
    observed_pc_plus4 = int(dut.pc_plus4.value)
    assert observed_pc == expected_pc, (
        f"{context}: expected pc=0x{expected_pc:08X}, observed pc=0x{observed_pc:08X}"
    )
    assert observed_pc_plus4 == expected_pc_plus4, (
        f"{context}: expected pc_plus4=0x{expected_pc_plus4:08X}, "
        f"observed pc_plus4=0x{observed_pc_plus4:08X}"
    )


@cocotb.test()
async def test_pc_unit_sequential_advance(dut):
    """Verify sequential PC + 0x00000004 advancement and pc_plus4 tracking when jump/branch controls are inactive."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = 0x00000024
    dut.rs1_data.value = 0x00000500

    await Timer(1, unit="ns")
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset while clk is low so pc remains at 0x00000000 until the next rising edge.
    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    _assert_pc_state(dut, 0x00000000, "after reset release before first clock edge")

    sequential_steps = (
        (0x00000024, 0x00000500, 0x00000004),
        (0x00000048, 0x00000600, 0x00000008),
        (0x0000008C, 0x00000700, 0x0000000C),
        (0x00000100, 0x00000800, 0x00000010),
    )

    for cycle, (imm_val, rs1_val, expected_pc) in enumerate(sequential_steps, start=1):
        dut.is_jal.value = 0
        dut.is_jalr.value = 0
        dut.branch_taken.value = 0
        dut.imm.value = imm_val
        dut.rs1_data.value = rs1_val

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        _assert_pc_state(
            dut,
            expected_pc,
            f"after sequential cycle {cycle} with imm=0x{imm_val:08X}, rs1_data=0x{rs1_val:08X}",
        )

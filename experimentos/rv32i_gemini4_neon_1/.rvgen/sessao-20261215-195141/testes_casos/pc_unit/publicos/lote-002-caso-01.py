import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

MASK32 = 0xFFFFFFFF


def _assert_pc_outputs(dut, expected_pc: int, context: str) -> None:
    expected_pc &= MASK32
    expected_pc_plus4 = (expected_pc + 0x00000004) & MASK32

    observed_pc = int(dut.pc.value)
    observed_pc_plus4 = int(dut.pc_plus4.value)

    assert observed_pc == expected_pc, (
        f"{context}: expected pc=0x{expected_pc:08X}, observed pc=0x{observed_pc:08X}"
    )
    assert observed_pc_plus4 == expected_pc_plus4, (
        f"{context}: expected pc_plus4=0x{expected_pc_plus4:08X}, "
        f"observed pc_plus4=0x{observed_pc_plus4:08X}"
    )


async def _step_clock(dut) -> None:
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")


@cocotb.test()
async def test_pc_unit_branch_taken_target(dut):
    """Verify taken-branch PC-relative updates across positive, negative, and zero offsets."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = 0x00000000
    dut.rs1_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support sequence: asynchronous reset and sequential advance to a non-zero PC (0x00000010).
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    for _ in range(4):
        await _step_clock(dut)
    _assert_pc_outputs(dut, 0x00000010, "Precondition non-zero PC")

    # Enable taken conditional branch mode with jump selectors inactive.
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 1

    # 1. Forward taken branch with positive offset (0x00000010 + 0x00000028 = 0x00000038).
    # Distinct candidates: pc=0x00000010, pc+4=0x00000014, pc+imm=0x00000038,
    # rs1_data=0x00000500, rs1_data+imm=0x00000528, imm=0x00000028.
    dut.imm.value = 0x00000028
    dut.rs1_data.value = 0x00000500
    await _step_clock(dut)
    _assert_pc_outputs(dut, 0x00000038, "Forward taken branch (positive imm)")

    # 2. Backward taken branch with negative two's-complement offset
    # (0x00000038 + 0xFFFFFFE4 = 0x0000001C mod 2^32).
    # Distinct candidates: pc=0x00000038, pc+4=0x0000003C, pc+imm=0x0000001C,
    # rs1_data=0x00000600, rs1_data+imm=0x000005E4, imm=0xFFFFFFE4.
    dut.imm.value = 0xFFFFFFE4
    dut.rs1_data.value = 0x00000600
    await _step_clock(dut)
    _assert_pc_outputs(dut, 0x0000001C, "Backward taken branch (negative imm)")

    # 3. Zero-offset taken branch preserves PC across consecutive cycles
    # (0x0000001C + 0x00000000 = 0x0000001C).
    # Distinct candidates: pc/target=0x0000001C, pc+4=0x00000020,
    # rs1_data/rs1_data+imm=0x00000700, imm=0x00000000.
    dut.imm.value = 0x00000000
    dut.rs1_data.value = 0x00000700
    await _step_clock(dut)
    _assert_pc_outputs(dut, 0x0000001C, "Zero-offset taken branch (cycle 1)")

    await _step_clock(dut)
    _assert_pc_outputs(dut, 0x0000001C, "Zero-offset taken branch (cycle 2)")

    # 4. Backward taken branch wrapping below 0x00000000 modulo 2^32
    # (0x0000001C + 0xFFFFFFE0 = 0xFFFFFFFC, pc_plus4 = 0x00000000).
    # Distinct candidates: pc=0x0000001C, pc+4=0x00000020, pc+imm=0xFFFFFFFC,
    # rs1_data=0x00000800, rs1_data+imm=0x000007E0, imm=0xFFFFFFE0.
    dut.imm.value = 0xFFFFFFE0
    dut.rs1_data.value = 0x00000800
    await _step_clock(dut)
    _assert_pc_outputs(dut, 0xFFFFFFFC, "Backward taken branch with 32-bit underflow wrap")

    # 5. Forward taken branch wrapping across 0xFFFFFFFF modulo 2^32
    # (0xFFFFFFFC + 0x00000020 = 0x0000001C, pc_plus4 = 0x00000020).
    # Distinct candidates: pc=0xFFFFFFFC, pc+4=0x00000000, pc+imm=0x0000001C,
    # rs1_data=0x00000900, rs1_data+imm=0x00000920, imm=0x00000020.
    dut.imm.value = 0x00000020
    dut.rs1_data.value = 0x00000900
    await _step_clock(dut)
    _assert_pc_outputs(dut, 0x0000001C, "Forward taken branch with 32-bit overflow wrap")

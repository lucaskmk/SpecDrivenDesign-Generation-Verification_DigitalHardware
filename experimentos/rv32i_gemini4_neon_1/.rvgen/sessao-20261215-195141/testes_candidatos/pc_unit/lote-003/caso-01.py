import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

MASK32 = 0xFFFFFFFF
JALR_MASK = 0xFFFFFFFE
PC_STEP = 0x00000004


async def _step_clock(dut):
    """Advance one rising clock edge and allow registered outputs to settle."""
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")


def _assert_outputs(dut, expected_pc, label):
    """Check public pc and pc_plus4 outputs against expected 32-bit values."""
    expected_pc_plus4 = (expected_pc + PC_STEP) & MASK32
    observed_pc = int(dut.pc.value)
    observed_pc_plus4 = int(dut.pc_plus4.value)

    assert observed_pc == expected_pc, (
        f"{label}: expected pc=0x{expected_pc:08X}, observed pc=0x{observed_pc:08X}"
    )
    assert observed_pc_plus4 == expected_pc_plus4, (
        f"{label}: expected pc_plus4=0x{expected_pc_plus4:08X}, "
        f"observed pc_plus4=0x{observed_pc_plus4:08X}"
    )


@cocotb.test()
async def test_pc_unit_jal_target_selection(dut):
    """Verify JAL PC-relative target selection via is_jal with is_jalr=0 and branch_taken=0."""
    # Drive all inputs to known states before starting the single DUT clock.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = 0x00000000
    dut.rs1_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support setup: asynchronous reset and sequential advancement to a non-zero pc (0x00000008).
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await _step_clock(dut)
    await _step_clock(dut)
    current_pc = int(dut.pc.value)
    assert current_pc == 0x00000008, (
        f"Setup precondition failed: expected starting pc=0x00000008, "
        f"observed pc=0x{current_pc:08X}"
    )

    # Assert only is_jal while keeping is_jalr and branch_taken inactive throughout.
    dut.is_jal.value = 1
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0

    # Non-zero displacement cases with pairwise-distinct candidate addresses:
    # prev_pc, (prev_pc + 0x00000004) mod 2^32, (prev_pc + imm) mod 2^32,
    # ((rs1_data + imm) mod 2^32) & 0xFFFFFFFE, rs1_data, and imm.
    jal_steps_before_halt = [
        ("JAL forward positive displacement", 0x00000040, 0x00001000),
        ("JAL backward negative displacement", 0xFFFFFFE4, 0x00002000),
    ]

    for label, imm_val, rs1_val in jal_steps_before_halt:
        expected_pc = (current_pc + imm_val) & MASK32
        candidates = {
            current_pc,
            (current_pc + PC_STEP) & MASK32,
            expected_pc,
            (rs1_val + imm_val) & JALR_MASK,
            rs1_val,
            imm_val,
        }
        assert len(candidates) == 6, f"{label}: test candidates must be pairwise distinct"

        dut.imm.value = imm_val
        dut.rs1_data.value = rs1_val
        await _step_clock(dut)
        _assert_outputs(dut, expected_pc, label)
        current_pc = expected_pc

    # Zero-displacement JAL x0, 0 halt-loop persistence across repeated rising edges.
    halt_imm = 0x00000000
    halt_rs1 = 0x00003005
    halt_candidates = {
        current_pc,
        (current_pc + PC_STEP) & MASK32,
        (halt_rs1 + halt_imm) & JALR_MASK,
        halt_rs1,
        halt_imm,
    }
    assert len(halt_candidates) == 5, "JAL zero-offset halt loop: non-target candidates must be distinct"

    dut.imm.value = halt_imm
    dut.rs1_data.value = halt_rs1
    for cycle_idx in range(1, 4):
        await _step_clock(dut)
        _assert_outputs(dut, current_pc, f"JAL zero-offset halt loop cycle {cycle_idx}")

    # Odd-offset bit-0 preservation and 32-bit modular wrap-around (underflow and overflow).
    jal_steps_after_halt = [
        ("JAL odd displacement bit-0 preservation", 0x00000015, 0x00004000),
        ("JAL negative underflow 32-bit wrap-around", 0xFFFFFFBC, 0x00005000),
        ("JAL positive overflow 32-bit wrap-around", 0x00000023, 0x00006000),
    ]

    for label, imm_val, rs1_val in jal_steps_after_halt:
        expected_pc = (current_pc + imm_val) & MASK32
        candidates = {
            current_pc,
            (current_pc + PC_STEP) & MASK32,
            expected_pc,
            (rs1_val + imm_val) & JALR_MASK,
            rs1_val,
            imm_val,
        }
        assert len(candidates) == 6, f"{label}: test candidates must be pairwise distinct"

        dut.imm.value = imm_val
        dut.rs1_data.value = rs1_val
        await _step_clock(dut)
        _assert_outputs(dut, expected_pc, label)
        current_pc = expected_pc

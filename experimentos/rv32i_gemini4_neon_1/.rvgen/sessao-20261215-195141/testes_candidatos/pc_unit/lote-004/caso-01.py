import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

MASK_32 = 0xFFFFFFFF
JALR_LSB_MASK = 0xFFFFFFFE
PC_STEP = 0x00000004


def _assert_pc_outputs(dut, expected_pc: int, context: str) -> None:
    expected_pc_plus4 = (expected_pc + PC_STEP) & MASK_32
    observed_pc = int(dut.pc.value)
    observed_pc_plus4 = int(dut.pc_plus4.value)

    assert observed_pc == expected_pc, (
        f"{context}: expected pc=0x{expected_pc:08X}, "
        f"observed pc=0x{observed_pc:08X}"
    )
    assert observed_pc_plus4 == expected_pc_plus4, (
        f"{context}: expected pc_plus4=0x{expected_pc_plus4:08X}, "
        f"observed pc_plus4=0x{observed_pc_plus4:08X}"
    )


@cocotb.test()
async def test_pc_unit_jalr_target_selection(dut):
    """Verify JALR target selection with rs1_data base independence, post-addition LSB clearing, carry propagation, negative offsets, and 32-bit wrap-around."""
    # Drive all declared inputs to known initial values with async reset active.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.imm.value = 0x00000000
    dut.rs1_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    _assert_pc_outputs(dut, 0x00000000, "asynchronous reset")

    # Release reset while clk is low, before the next rising edge.
    await FallingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")
    _assert_pc_outputs(dut, 0x00000000, "reset release prior to clock edge")

    # Support sequence: advance sequentially to a non-zero PC (0x00000008).
    for expected_seq_pc in (0x00000004, 0x00000008):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        _assert_pc_outputs(
            dut,
            expected_seq_pc,
            f"support sequential advance to 0x{expected_seq_pc:08X}",
        )

    jalr_cases = [
        (
            "even rs1_data + even imm",
            0x00001200,
            0x00000040,
            0x00001240,
        ),
        (
            "odd rs1_data + even imm (clear LSB)",
            0x00002405,
            0x00000018,
            0x0000241C,
        ),
        (
            "even rs1_data + odd imm (clear LSB)",
            0x00003604,
            0x00000019,
            0x0000361C,
        ),
        (
            "odd rs1_data + positive odd imm (bit-0 carry before LSB clear)",
            0x00004805,
            0x00000001,
            0x00004806,
        ),
        (
            "odd rs1_data + negative odd imm (bit-0 carry with negative offset)",
            0x00005A05,
            0xFFFFFFFF,
            0x00005A04,
        ),
        (
            "signed backward displacement (negative imm with LSB clear)",
            0x00006C50,
            0xFFFFFFF3,
            0x00006C42,
        ),
        (
            "32-bit overflow wrap-around with odd pre-mask sum",
            0xFFFFFFFF,
            0x00000012,
            0x00000010,
        ),
    ]

    for label, rs1_data, imm, expected_pc in jalr_cases:
        current_pc = int(dut.pc.value)
        seq_candidate = (current_pc + PC_STEP) & MASK_32
        pc_rel_candidate = (current_pc + imm) & MASK_32
        jalr_candidate = ((rs1_data + imm) & MASK_32) & JALR_LSB_MASK

        assert jalr_candidate == expected_pc, (
            f"{label}: expected_pc=0x{expected_pc:08X} does not match "
            f"computed JALR target 0x{jalr_candidate:08X}"
        )
        candidates = (
            current_pc,
            seq_candidate,
            pc_rel_candidate,
            expected_pc,
            rs1_data,
            imm,
        )
        assert len(set(candidates)) == len(candidates), (
            f"{label}: target candidates are not pairwise distinct: "
            f"{[f'0x{v:08X}' for v in candidates]}"
        )

        dut.is_jal.value = 0
        dut.is_jalr.value = 1
        dut.branch_taken.value = 0
        dut.rs1_data.value = rs1_data
        dut.imm.value = imm

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        _assert_pc_outputs(
            dut,
            expected_pc,
            f"JALR {label} (prev_pc=0x{current_pc:08X}, "
            f"rs1_data=0x{rs1_data:08X}, imm=0x{imm:08X})",
        )

import cocotb
from cocotb.triggers import Timer


# Forwarding selector codes (2-bit vectors)
FWD_ID_EX = 0x0
FWD_EX_MEM = 0x1
FWD_MEM_WB = 0x2
FWD_NEVER = 0x3

# Register indices (5-bit vectors)
TEST_INDEX = 0x0C
BASE_EX_RS1 = 0x11
BASE_EX_RS2 = 0x12
BASE_EX_RS3 = 0x13
BASE_EX_RD = 0x07
BASE_MEM_RD = 0x0A
BASE_WB_RD = 0x09

CONTROL_OUTPUTS = (
    "stall_pc",
    "stall_if_id",
    "stall_id_ex",
    "flush_if_id",
    "flush_id_ex",
    "flush_ex_mem",
    "unit_flush",
)

FWD_OUTPUTS = ("fwd_a", "fwd_b", "fwd_c")


def drive_idle_baseline(dut):
    """Drive every input port with the idle baseline of the test strategy."""
    # ID stage inputs
    dut.id_rs1.value = 0x01
    dut.id_rs2.value = 0x02
    dut.id_rs3.value = 0x03
    dut.id_rs1_int_used.value = 0
    dut.id_rs2_int_used.value = 0
    dut.id_rs1_fp_used.value = 0
    dut.id_rs2_fp_used.value = 0
    dut.id_rs3_fp_used.value = 0
    dut.id_valid.value = 0
    dut.id_serial.value = 0

    # EX stage inputs
    dut.ex_rs1.value = BASE_EX_RS1
    dut.ex_rs2.value = BASE_EX_RS2
    dut.ex_rs3.value = BASE_EX_RS3
    dut.ex_rs1_fp.value = 0
    dut.ex_rs2_fp.value = 0
    dut.ex_rd.value = BASE_EX_RD
    dut.ex_reg_write.value = 0
    dut.ex_fp_write.value = 0
    dut.ex_mem_read.value = 0
    dut.ex_valid.value = 0
    dut.ex_serial.value = 0

    # MEM stage inputs
    dut.mem_rd.value = BASE_MEM_RD
    dut.mem_reg_write.value = 0
    dut.mem_fp_write.value = 0
    dut.mem_valid.value = 0
    dut.mem_serial.value = 0

    # WB stage inputs
    dut.wb_rd.value = BASE_WB_RD
    dut.wb_reg_write.value = 0
    dut.wb_fp_write.value = 0

    # Control inputs
    dut.exec_busy.value = 0
    dut.ex_redirect.value = 0
    dut.mem_redirect.value = 0


def read_resolved(dut, name, step):
    """Read an output port, asserting every bit is resolved to 0 or 1."""
    text = str(getattr(dut, name).value)
    assert len(text) > 0 and all(ch in "01" for ch in text), (
        f"[{step}] {name} is not fully resolved: expected only 0/1 bits, "
        f"observed '{text}'"
    )
    return int(text, 2)


def check_outputs(dut, step, expected_fwd_a):
    """Check all ten outputs for the given step."""
    observed_a = read_resolved(dut, "fwd_a", step)
    observed_b = read_resolved(dut, "fwd_b", step)
    observed_c = read_resolved(dut, "fwd_c", step)

    assert observed_a != FWD_NEVER, (
        f"[{step}] fwd_a shows the never-produced code: expected 0x{expected_fwd_a:X}, "
        f"observed 0x{observed_a:X}"
    )
    assert observed_a == expected_fwd_a, (
        f"[{step}] fwd_a mismatch: expected 0x{expected_fwd_a:X}, "
        f"observed 0x{observed_a:X}"
    )
    assert observed_b == FWD_ID_EX, (
        f"[{step}] fwd_b mismatch: expected 0x{FWD_ID_EX:X} (ID/EX value), "
        f"observed 0x{observed_b:X}"
    )
    assert observed_c == FWD_ID_EX, (
        f"[{step}] fwd_c mismatch: expected 0x{FWD_ID_EX:X} (ID/EX value), "
        f"observed 0x{observed_c:X}"
    )

    for name in CONTROL_OUTPUTS:
        observed = read_resolved(dut, name, step)
        assert observed == 0, (
            f"[{step}] {name} mismatch: expected 0 (inactive), observed {observed}"
        )


@cocotb.test()
async def test_fwd_a_integer_ex_mem_priority_over_mem_wb(dut):
    """Integer operand A matched by both EX/MEM and MEM/WB selects EX/MEM (0x1)."""
    # Support: idle baseline, all selectors on ID/EX code, all controls inactive.
    drive_idle_baseline(dut)
    await Timer(1, unit="ns")
    check_outputs(dut, "idle baseline", FWD_ID_EX)

    # Support: MEM/WB-only integer match on operand A (already witnessed).
    dut.ex_rs1.value = TEST_INDEX
    dut.ex_rs1_fp.value = 0
    dut.wb_rd.value = TEST_INDEX
    dut.wb_reg_write.value = 1
    await Timer(1, unit="ns")
    check_outputs(dut, "MEM/WB-only match", FWD_MEM_WB)

    # Focal: EX/MEM also writes the same integer index; EX/MEM must win.
    dut.mem_rd.value = TEST_INDEX
    dut.mem_reg_write.value = 1
    await Timer(1, unit="ns")
    check_outputs(dut, "EX/MEM and MEM/WB both match", FWD_EX_MEM)

    # Follow-up: disable only the EX/MEM integer write; fall back to MEM/WB.
    dut.mem_reg_write.value = 0
    await Timer(1, unit="ns")
    check_outputs(dut, "EX/MEM write disabled, MEM/WB still matching", FWD_MEM_WB)

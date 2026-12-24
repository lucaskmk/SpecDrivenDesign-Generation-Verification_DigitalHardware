import cocotb
from cocotb.triggers import Timer


# Forwarding selector codes (2-bit vectors)
FWD_ID_EX = 0x0
FWD_EX_MEM = 0x1
FWD_MEM_WB = 0x2
FWD_NEVER = 0x3

# Non-zero integer test index, distinct from every baseline index
TEST_INDEX = 0x0C

FWD_OUTPUTS = ("fwd_a", "fwd_b", "fwd_c")
CONTROL_OUTPUTS = (
    "stall_pc",
    "stall_if_id",
    "stall_id_ex",
    "flush_if_id",
    "flush_id_ex",
    "flush_ex_mem",
    "unit_flush",
)


def idle_baseline():
    """Idle baseline: all single-bit inputs 0, pairwise-distinct non-zero indices."""
    return {
        "id_rs1": 0x01,
        "id_rs2": 0x02,
        "id_rs3": 0x03,
        "id_rs1_int_used": 0,
        "id_rs2_int_used": 0,
        "id_rs1_fp_used": 0,
        "id_rs2_fp_used": 0,
        "id_rs3_fp_used": 0,
        "id_valid": 0,
        "id_serial": 0,
        "ex_rs1": 0x11,
        "ex_rs2": 0x12,
        "ex_rs3": 0x13,
        "ex_rs1_fp": 0,
        "ex_rs2_fp": 0,
        "ex_rd": 0x07,
        "ex_reg_write": 0,
        "ex_fp_write": 0,
        "ex_mem_read": 0,
        "ex_valid": 0,
        "ex_serial": 0,
        "mem_rd": 0x0A,
        "mem_reg_write": 0,
        "mem_fp_write": 0,
        "mem_valid": 0,
        "mem_serial": 0,
        "wb_rd": 0x09,
        "wb_reg_write": 0,
        "wb_fp_write": 0,
        "exec_busy": 0,
        "ex_redirect": 0,
        "mem_redirect": 0,
    }


async def apply_vector(dut, vector):
    """Drive every input port and wait for combinational settling."""
    for name, value in vector.items():
        getattr(dut, name).value = value
    await Timer(1, unit="ns")


def read_resolved(dut, name, label):
    """Read an output, asserting that every bit is resolved to 0 or 1."""
    text = str(getattr(dut, name).value)
    assert len(text) > 0 and all(ch in "01" for ch in text), (
        f"[{label}] {name} is not fully resolved: expected only 0/1 bits, "
        f"observed '{text}'"
    )
    return int(text, 2)


def check_outputs(dut, label, exp_a, exp_b, exp_c):
    """Check all ten outputs: three selectors and seven inactive controls."""
    expected_fwd = {"fwd_a": exp_a, "fwd_b": exp_b, "fwd_c": exp_c}
    for name in FWD_OUTPUTS:
        observed = read_resolved(dut, name, label)
        assert observed != FWD_NEVER, (
            f"[{label}] {name} shows the never-produced code: "
            f"expected 0x{expected_fwd[name]:X}, observed 0x{observed:X}"
        )
        assert observed == expected_fwd[name], (
            f"[{label}] {name} mismatch: expected 0x{expected_fwd[name]:X}, "
            f"observed 0x{observed:X}"
        )
    for name in CONTROL_OUTPUTS:
        observed = read_resolved(dut, name, label)
        assert observed == 0, (
            f"[{label}] {name} mismatch: expected 0 (inactive), observed {observed}"
        )


@cocotb.test()
async def test_fwd_a_int_operand_ignores_ex_mem_fp_writer(dut):
    """Integer operand A must not forward from a same-index EX/MEM FP-only writer."""
    vector = idle_baseline()

    # Support: idle baseline -> all selectors on the ID/EX code, controls idle.
    await apply_vector(dut, vector)
    check_outputs(dut, "idle baseline", FWD_ID_EX, FWD_ID_EX, FWD_ID_EX)

    # Support: equal-index EX/MEM integer writer proves the path is live.
    vector["ex_rs1"] = TEST_INDEX
    vector["ex_rs1_fp"] = 0
    vector["mem_rd"] = TEST_INDEX
    vector["mem_reg_write"] = 1
    vector["mem_fp_write"] = 0
    await apply_vector(dut, vector)
    check_outputs(
        dut, "support: EX/MEM integer writer", FWD_EX_MEM, FWD_ID_EX, FWD_ID_EX
    )

    # Focal: same indices, EX/MEM writes only the FP bank -> no match.
    vector["mem_reg_write"] = 0
    vector["mem_fp_write"] = 1
    await apply_vector(dut, vector)

    observed_a = read_resolved(dut, "fwd_a", "focal: EX/MEM FP-only writer")
    assert observed_a != FWD_EX_MEM, (
        "[focal: EX/MEM FP-only writer] integer operand A forwarded from an "
        f"FP-bank writer: expected 0x{FWD_ID_EX:X}, observed 0x{observed_a:X}"
    )
    check_outputs(
        dut, "focal: EX/MEM FP-only writer", FWD_ID_EX, FWD_ID_EX, FWD_ID_EX
    )

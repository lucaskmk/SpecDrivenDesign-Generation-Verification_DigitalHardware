import cocotb
from cocotb.triggers import Timer


FWD_ID_EX = 0x0
FWD_EX_MEM = 0x1
FWD_MEM_WB = 0x2
FWD_NEVER = 0x3

TEST_INDEX = 0x0C

CONTROL_OUTPUTS = (
    "stall_pc",
    "stall_if_id",
    "stall_id_ex",
    "flush_if_id",
    "flush_id_ex",
    "flush_ex_mem",
    "unit_flush",
)

SELECTOR_OUTPUTS = ("fwd_a", "fwd_b", "fwd_c")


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
    dut.ex_rs1.value = 0x11
    dut.ex_rs2.value = 0x12
    dut.ex_rs3.value = 0x13
    dut.ex_rs1_fp.value = 0
    dut.ex_rs2_fp.value = 0
    dut.ex_rd.value = 0x07
    dut.ex_reg_write.value = 0
    dut.ex_fp_write.value = 0
    dut.ex_mem_read.value = 0
    dut.ex_valid.value = 0
    dut.ex_serial.value = 0

    # MEM stage inputs
    dut.mem_rd.value = 0x0A
    dut.mem_reg_write.value = 0
    dut.mem_fp_write.value = 0
    dut.mem_valid.value = 0
    dut.mem_serial.value = 0

    # WB stage inputs
    dut.wb_rd.value = 0x09
    dut.wb_reg_write.value = 0
    dut.wb_fp_write.value = 0

    # Control inputs
    dut.exec_busy.value = 0
    dut.ex_redirect.value = 0
    dut.mem_redirect.value = 0


def read_resolved(dut, name):
    """Return the integer value of an output, asserting every bit is 0 or 1."""
    value = getattr(dut, name).value
    text = str(value)
    resolved = len(text) > 0 and all(ch in "01" for ch in text)
    assert resolved, (
        f"{name} has unresolved bits: expected only 0/1, observed {text}"
    )
    return int(text, 2)


def check_outputs(dut, expected_a, expected_b, expected_c, context):
    """Check all ten outputs: three selectors and seven idle controls."""
    expected = {"fwd_a": expected_a, "fwd_b": expected_b, "fwd_c": expected_c}
    for name in SELECTOR_OUTPUTS:
        observed = read_resolved(dut, name)
        assert observed != FWD_NEVER, (
            f"{context}: {name} shows the never-produced code 0x3, "
            f"expected 0x{expected[name]:X}"
        )
        assert observed == expected[name], (
            f"{context}: {name} mismatch: expected 0x{expected[name]:X}, "
            f"observed 0x{observed:X}"
        )
    for name in CONTROL_OUTPUTS:
        observed = read_resolved(dut, name)
        assert observed == 0, (
            f"{context}: {name} mismatch: expected 0 (inactive), "
            f"observed {observed}"
        )


@cocotb.test()
async def test_fwd_a_from_mem_wb_integer(dut):
    """Integer operand A matching only the MEM/WB integer writer selects 0x2."""
    # Idle baseline: no producer enabled, distinct non-zero indices.
    drive_idle_baseline(dut)
    await Timer(1, unit="ns")
    check_outputs(dut, FWD_ID_EX, FWD_ID_EX, FWD_ID_EX, "idle baseline")

    # Operand A reads integer index 0x0C; nothing writes it yet.
    dut.ex_rs1.value = TEST_INDEX
    dut.ex_rs1_fp.value = 0
    await Timer(1, unit="ns")
    check_outputs(
        dut, FWD_ID_EX, FWD_ID_EX, FWD_ID_EX, "operand A index 0x0C, no writer"
    )

    # WB destination equals the operand A index, but the write is disabled.
    dut.wb_rd.value = TEST_INDEX
    await Timer(1, unit="ns")
    check_outputs(
        dut, FWD_ID_EX, FWD_ID_EX, FWD_ID_EX, "wb_rd 0x0C with wb_reg_write 0"
    )

    # Focal vector: only MEM/WB holds an enabled integer writer to 0x0C.
    # MEM keeps its distinct baseline destination 0x0A with both enables off.
    dut.wb_reg_write.value = 1
    await Timer(1, unit="ns")
    check_outputs(
        dut, FWD_MEM_WB, FWD_ID_EX, FWD_ID_EX, "MEM/WB integer writer to 0x0C"
    )

    # Disabling the WB write again removes the match (purely combinational).
    dut.wb_reg_write.value = 0
    await Timer(1, unit="ns")
    check_outputs(
        dut, FWD_ID_EX, FWD_ID_EX, FWD_ID_EX, "wb_reg_write returned to 0"
    )

    # Re-enabling restores the MEM/WB selection: no memory of previous inputs.
    dut.wb_reg_write.value = 1
    await Timer(1, unit="ns")
    check_outputs(
        dut, FWD_MEM_WB, FWD_ID_EX, FWD_ID_EX, "MEM/WB integer writer re-enabled"
    )

import cocotb
from cocotb.triggers import Timer


FWD_ID_EX = 0x0
FWD_EX_MEM = 0x1
FWD_MEM_WB = 0x2
FWD_NEVER = 0x3

# Integer test index for operand A and its five one-bit neighbours
# (bit 0, bit 1, bit 2, bit 3, bit 4 flipped, in that order).
TEST_INDEX = 0x0C
NEIGHBOURS = [
    (0, 0x0D),
    (1, 0x0E),
    (2, 0x08),
    (3, 0x04),
    (4, 0x1C),
]

BASELINE_EX_RS2 = 0x12
BASELINE_EX_RS3 = 0x13

SELECTOR_OUTPUTS = ("fwd_a", "fwd_b", "fwd_c")
CONTROL_OUTPUTS = (
    "stall_pc",
    "stall_if_id",
    "stall_id_ex",
    "flush_if_id",
    "flush_id_ex",
    "flush_ex_mem",
    "unit_flush",
)


def drive_idle_baseline(dut):
    """Drive every input port to the idle baseline of the test strategy."""
    # ID stage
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

    # EX stage
    dut.ex_rs1.value = 0x11
    dut.ex_rs2.value = BASELINE_EX_RS2
    dut.ex_rs3.value = BASELINE_EX_RS3
    dut.ex_rs1_fp.value = 0
    dut.ex_rs2_fp.value = 0
    dut.ex_rd.value = 0x07
    dut.ex_reg_write.value = 0
    dut.ex_fp_write.value = 0
    dut.ex_mem_read.value = 0
    dut.ex_valid.value = 0
    dut.ex_serial.value = 0

    # MEM stage
    dut.mem_rd.value = 0x0A
    dut.mem_reg_write.value = 0
    dut.mem_fp_write.value = 0
    dut.mem_valid.value = 0
    dut.mem_serial.value = 0

    # WB stage
    dut.wb_rd.value = 0x09
    dut.wb_reg_write.value = 0
    dut.wb_fp_write.value = 0

    # Control
    dut.exec_busy.value = 0
    dut.ex_redirect.value = 0
    dut.mem_redirect.value = 0


def read_outputs(dut, context):
    """Read all ten outputs, checking that every bit is resolved to 0 or 1."""
    observed = {}
    for name in SELECTOR_OUTPUTS + CONTROL_OUTPUTS:
        value = getattr(dut, name).value
        assert value.is_resolvable, (
            f"{context}: output {name} is not resolved to 0/1, observed {value}"
        )
        observed[name] = int(value)
    return observed


def check_outputs(dut, context, exp_fwd_a):
    """Check all ten outputs: fwd_a as given, everything else idle."""
    observed = read_outputs(dut, context)

    for name in SELECTOR_OUTPUTS:
        assert observed[name] != FWD_NEVER, (
            f"{context}: {name} shows the never-produced code 0x3, "
            f"observed 0x{observed[name]:X}"
        )

    assert observed["fwd_a"] == exp_fwd_a, (
        f"{context}: fwd_a expected 0x{exp_fwd_a:X}, "
        f"observed 0x{observed['fwd_a']:X}"
    )
    assert observed["fwd_b"] == FWD_ID_EX, (
        f"{context}: fwd_b expected 0x{FWD_ID_EX:X} (ID/EX), "
        f"observed 0x{observed['fwd_b']:X}"
    )
    assert observed["fwd_c"] == FWD_ID_EX, (
        f"{context}: fwd_c expected 0x{FWD_ID_EX:X} (ID/EX), "
        f"observed 0x{observed['fwd_c']:X}"
    )

    for name in CONTROL_OUTPUTS:
        assert observed[name] == 0, (
            f"{context}: {name} expected 0 (inactive), observed {observed[name]}"
        )


@cocotb.test()
async def test_fwd_a_int_ex_mem_one_bit_neighbour_no_match(dut):
    """Enabled EX/MEM integer writer to a one-bit-neighbour index never
    forwards to integer operand A (full 5-bit index comparison)."""
    # Idle baseline: all selectors at the ID/EX code, all controls inactive.
    drive_idle_baseline(dut)
    await Timer(1, unit="ns")
    check_outputs(dut, "idle baseline", FWD_ID_EX)

    # Operand A: integer bank, source index 0x0C. EX/MEM integer writer on.
    dut.ex_rs1.value = TEST_INDEX
    dut.ex_rs1_fp.value = 0
    dut.mem_reg_write.value = 1

    # Support only: an equal destination index shows that the enable and the
    # operand A routing are live.
    dut.mem_rd.value = TEST_INDEX
    await Timer(1, unit="ns")
    check_outputs(
        dut,
        f"support vector mem_rd=0x{TEST_INDEX:02X} equal to ex_rs1",
        FWD_EX_MEM,
    )

    # Focal vectors: one neighbour per bit position, enable still asserted.
    for bit, neighbour in NEIGHBOURS:
        assert neighbour == (TEST_INDEX ^ (1 << bit)), (
            f"test table error: expected 0x{TEST_INDEX ^ (1 << bit):02X} for "
            f"bit {bit}, observed 0x{neighbour:02X}"
        )
        assert neighbour != 0x00, (
            f"test table error: expected a non-zero neighbour, "
            f"observed 0x{neighbour:02X}"
        )
        assert neighbour not in (BASELINE_EX_RS2, BASELINE_EX_RS3), (
            f"test table error: expected a neighbour distinct from operand "
            f"B/C indices, observed 0x{neighbour:02X}"
        )

        dut.mem_rd.value = neighbour
        await Timer(1, unit="ns")
        check_outputs(
            dut,
            f"mem_rd=0x{neighbour:02X} (bit {bit} flipped from "
            f"ex_rs1=0x{TEST_INDEX:02X}), mem_reg_write=1",
            FWD_ID_EX,
        )

    # Leave the DUT at the idle baseline.
    drive_idle_baseline(dut)
    await Timer(1, unit="ns")
    check_outputs(dut, "idle baseline after sweep", FWD_ID_EX)

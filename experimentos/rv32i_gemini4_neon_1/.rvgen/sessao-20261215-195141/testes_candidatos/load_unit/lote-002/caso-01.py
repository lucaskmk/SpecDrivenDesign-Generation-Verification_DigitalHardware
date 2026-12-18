import cocotb
from cocotb.triggers import Timer

FUNCT3_LB = 0x0
FUNCT3_LBU = 0x4


async def _assert_load_data(dut, expected, context):
    """Wait for combinational settlement and assert exact 32-bit load_data."""
    await Timer(1, unit="ns")
    observed = int(dut.load_data.value)
    mem_data = int(dut.mem_data.value)
    addr_offset = int(dut.addr_offset.value)
    funct3 = int(dut.funct3.value)
    assert observed == expected, (
        f"{context} (mem_data=0x{mem_data:08X}, addr_offset=0x{addr_offset:X}, "
        f"funct3=0x{funct3:X}): expected 0x{expected:08X}, got 0x{observed:08X}"
    )


@cocotb.test()
async def test_load_unit_byte_lanes_lb_lbu(dut):
    """Verify LB and LBU little-endian byte extraction, sign/zero extension, and boundaries."""
    # Distinct-lane words with opposite sign polarities per lane:
    # Word A: lane 0x0=0x11 (+), lane 0x1=0x82 (-), lane 0x2=0x73 (+), lane 0x3=0xF4 (-)
    # Word B: lane 0x0=0x91 (-), lane 0x1=0x32 (+), lane 0x2=0xE3 (-), lane 0x3=0x64 (+)
    word_a = 0xF4738211
    word_b = 0x64E33291
    boundary_word = 0xFF807F00

    # Initialize all input ports to known values before first observation.
    dut.mem_data.value = word_a
    dut.addr_offset.value = 0x0
    dut.funct3.value = FUNCT3_LB

    # 1. Sweep addr_offset across all four lanes for Word A under LB and LBU.
    word_a_lb = (
        (0x0, 0x00000011),
        (0x1, 0xFFFFFF82),
        (0x2, 0x00000073),
        (0x3, 0xFFFFFFF4),
    )
    for offset, expected in word_a_lb:
        dut.addr_offset.value = offset
        await _assert_load_data(dut, expected, "Word A LB lane sweep")

    dut.funct3.value = FUNCT3_LBU
    word_a_lbu = (
        (0x0, 0x00000011),
        (0x1, 0x00000082),
        (0x2, 0x00000073),
        (0x3, 0x000000F4),
    )
    for offset, expected in word_a_lbu:
        dut.addr_offset.value = offset
        await _assert_load_data(dut, expected, "Word A LBU lane sweep")

    # 2. Sweep addr_offset across all four lanes for complementary Word B under LB and LBU.
    dut.mem_data.value = word_b
    dut.funct3.value = FUNCT3_LB
    word_b_lb = (
        (0x0, 0xFFFFFF91),
        (0x1, 0x00000032),
        (0x2, 0xFFFFFFE3),
        (0x3, 0x00000064),
    )
    for offset, expected in word_b_lb:
        dut.addr_offset.value = offset
        await _assert_load_data(dut, expected, "Word B LB lane sweep")

    dut.funct3.value = FUNCT3_LBU
    word_b_lbu = (
        (0x0, 0x00000091),
        (0x1, 0x00000032),
        (0x2, 0x000000E3),
        (0x3, 0x00000064),
    )
    for offset, expected in word_b_lbu:
        dut.addr_offset.value = offset
        await _assert_load_data(dut, expected, "Word B LBU lane sweep")

    # 3. Isolate funct3 toggling (LB -> LBU -> LB) on fixed mem_data and addr_offset.
    # Upper 24 bits change if and only if bit 7 of the selected byte is set.
    funct3_toggle_cases = (
        (word_a, 0x0, 0x00000011, 0x00000011),
        (word_a, 0x1, 0xFFFFFF82, 0x00000082),
        (word_a, 0x3, 0xFFFFFFF4, 0x000000F4),
        (word_b, 0x0, 0xFFFFFF91, 0x00000091),
        (word_b, 0x1, 0x00000032, 0x00000032),
        (word_b, 0x2, 0xFFFFFFE3, 0x000000E3),
    )
    for word, offset, expected_lb, expected_lbu in funct3_toggle_cases:
        dut.mem_data.value = word
        dut.addr_offset.value = offset
        dut.funct3.value = FUNCT3_LB
        await _assert_load_data(dut, expected_lb, "Isolated funct3 toggle initial LB")

        dut.funct3.value = FUNCT3_LBU
        await _assert_load_data(dut, expected_lbu, "Isolated funct3 toggle to LBU")

        dut.funct3.value = FUNCT3_LB
        await _assert_load_data(dut, expected_lb, "Isolated funct3 toggle back to LB")

    # 4. Verify byte sign-extension boundary values (0x00, 0x7F, 0x80, 0xFF).
    dut.mem_data.value = boundary_word
    boundary_cases = (
        (0x0, 0x00000000, 0x00000000),
        (0x1, 0x0000007F, 0x0000007F),
        (0x2, 0xFFFFFF80, 0x00000080),
        (0x3, 0xFFFFFFFF, 0x000000FF),
    )
    for offset, expected_lb, expected_lbu in boundary_cases:
        dut.addr_offset.value = offset
        dut.funct3.value = FUNCT3_LB
        await _assert_load_data(dut, expected_lb, "Byte boundary LB")

        dut.funct3.value = FUNCT3_LBU
        await _assert_load_data(dut, expected_lbu, "Byte boundary LBU")

    # 5. Single-port mem_data variation and unselected-lane isolation under LB.
    dut.addr_offset.value = 0x0
    dut.funct3.value = FUNCT3_LB
    dut.mem_data.value = word_a
    await _assert_load_data(dut, 0x00000011, "Single-port mem_data baseline lane 0x0")

    dut.mem_data.value = 0xFFFFFF11
    await _assert_load_data(dut, 0x00000011, "Unselected negative lanes isolated on positive lane 0x0")

    dut.mem_data.value = word_b
    await _assert_load_data(dut, 0xFFFFFF91, "Single-port mem_data polarity flip on lane 0x0")

    dut.addr_offset.value = 0x1
    dut.mem_data.value = word_a
    await _assert_load_data(dut, 0xFFFFFF82, "Single-port mem_data baseline lane 0x1")

    dut.mem_data.value = 0x00008200
    await _assert_load_data(dut, 0xFFFFFF82, "Unselected zero lanes isolated on negative lane 0x1")

    dut.mem_data.value = word_b
    await _assert_load_data(dut, 0x00000032, "Single-port mem_data polarity flip on lane 0x1")

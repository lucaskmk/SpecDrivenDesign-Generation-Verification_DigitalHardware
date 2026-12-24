import cocotb
from cocotb.triggers import Timer


# Reference word A from the contract: byte lanes 0..3 are 0x5D, 0x9C, 0x7B, 0x8A.
REFERENCE_WORD_A = 0x8A7B9C5D

# mem_width encoding for a byte access and load_unsigned value for zero extension.
MEM_WIDTH_BYTE = 0x0
LOAD_UNSIGNED_ZERO_EXTEND = 1

# T1 table, word A, load_unsigned = '1': addr_low -> expected full 32-bit load_data.
EXPECTED_BY_ADDR_LOW = {
    0x0: 0x0000005D,
    0x1: 0x0000009C,  # support point: lane 1 is already witnessed elsewhere
    0x2: 0x0000007B,
    0x3: 0x0000008A,
}


@cocotb.test()
async def test_load_unit_byte_lane_selection_zero_extended(dut):
    """LBU on word 0x8A7B9C5D: stepping only addr_low selects each byte lane."""
    # The entity is purely combinational (no clk, no rst): drive every input
    # to a known value before the first observation.
    dut.data_read_data.value = REFERENCE_WORD_A
    dut.mem_width.value = MEM_WIDTH_BYTE
    dut.load_unsigned.value = LOAD_UNSIGNED_ZERO_EXTEND
    dut.addr_low.value = 0x1
    await Timer(1, unit="ns")

    # Baseline (support only): the already-witnessed lane 1 configuration.
    baseline_expected = EXPECTED_BY_ADDR_LOW[0x1]
    baseline_observed = int(dut.load_data.value)
    assert baseline_observed == baseline_expected, (
        f"baseline load_data mismatch for data_read_data=0x{REFERENCE_WORD_A:08X}, "
        f"addr_low=0x1, mem_width=0x{MEM_WIDTH_BYTE:X}, "
        f"load_unsigned={LOAD_UNSIGNED_ZERO_EXTEND}: "
        f"expected 0x{baseline_expected:08X}, observed 0x{baseline_observed:08X}"
    )

    # Focal sequence: vary only addr_low; all other inputs stay untouched.
    samples = {}
    for addr_low in (0x0, 0x1, 0x2, 0x3):
        dut.addr_low.value = addr_low
        await Timer(1, unit="ns")

        expected = EXPECTED_BY_ADDR_LOW[addr_low]
        observed = int(dut.load_data.value)
        samples[addr_low] = observed

        assert observed == expected, (
            f"load_data mismatch for data_read_data=0x{REFERENCE_WORD_A:08X}, "
            f"addr_low=0x{addr_low:X}, mem_width=0x{MEM_WIDTH_BYTE:X}, "
            f"load_unsigned={LOAD_UNSIGNED_ZERO_EXTEND}: "
            f"expected 0x{expected:08X}, observed 0x{observed:08X}"
        )

        # Zero extension: the full 32-bit value must fit in the low byte,
        # so bits 31:8 are zero for every lane.
        assert observed <= 0x000000FF, (
            f"load_data upper bits not zero for addr_low=0x{addr_low:X}: "
            f"expected a value no greater than 0x000000FF, "
            f"observed 0x{observed:08X}"
        )

    # The four sampled values must be pairwise distinct, so a wrong lane
    # could not have gone unnoticed.
    lanes = sorted(samples)
    for i, lane_a in enumerate(lanes):
        for lane_b in lanes[i + 1:]:
            assert samples[lane_a] != samples[lane_b], (
                f"load_data did not change between addr_low=0x{lane_a:X} and "
                f"addr_low=0x{lane_b:X}: expected distinct values "
                f"0x{EXPECTED_BY_ADDR_LOW[lane_a]:08X} and "
                f"0x{EXPECTED_BY_ADDR_LOW[lane_b]:08X}, observed "
                f"0x{samples[lane_a]:08X} and 0x{samples[lane_b]:08X}"
            )

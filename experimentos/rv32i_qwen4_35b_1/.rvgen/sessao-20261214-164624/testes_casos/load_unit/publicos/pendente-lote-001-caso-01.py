import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lb_byte_lane_selection(dut):
    # Active-load LB scenario: reference word with four distinct bytes
    # (little-endian lanes: 0x21, 0x43, 0x65, 0x87). Select LB via funct3
    # and keep load active; the unit is purely combinational.
    dut.mem_data.value = 0x87654321
    dut.funct3.value = 0x0  # "000" = LB
    dut.load.value = 1      # load active

    # Step addr(1:0) through the four byte lanes, upper bits held at zero.
    expected = {
        0x00000000: 0x00000021,
        0x00000001: 0x00000043,
        0x00000002: 0x00000065,
        0x00000003: 0xFFFFFF87,
    }

    observed = []
    for addr, exp in expected.items():
        dut.addr.value = addr
        # Combinational unit: wait for settling, then sample result.
        await Timer(1, unit="ns")
        got = int(dut.result.value)
        assert got == exp, (
            f"LB at mem_data=0x87654321, addr={hex(addr)}, funct3=0x0, load=1: "
            f"expected result {hex(exp)}, got {hex(got)}"
        )
        observed.append(got)

    # All four observed lane results must be pairwise distinct, so any
    # wrong byte-lane mapping fails.
    assert len(set(observed)) == 4, (
        f"expected four pairwise distinct lane results, "
        f"got {[hex(v) for v in observed]}"
    )

    # Most-significant lane carries sign fill (ones above bit 7);
    # the lower lanes carry zeros above bit 7.
    assert observed[3] & 0xFFFFFF00 == 0xFFFFFF00, (
        f"expected ones above bit 7 (sign fill) for lane addr(1:0)=0x3, "
        f"got {hex(observed[3])}"
    )
    for lane in observed[:3]:
        assert lane & 0xFFFFFF00 == 0x00000000, (
            f"expected zeros above bit 7 for a positive lower lane, "
            f"got {hex(lane)}"
        )

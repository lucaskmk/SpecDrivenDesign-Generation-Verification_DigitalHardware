import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_fdiv_inexact_quotient_rne_raises_nx(dut):
    """FDIV.S 1.0 / 3.0 in RNE rounds to the upper neighbour with only NX."""
    max_edges = 64

    op_fdiv = 0x0
    rm_rne = 0x0
    dividend = 0x3F800000  # 1.0
    divisor = 0x40400000  # 3.0

    # Exact integer derivation of the expected value:
    #   1/3 = 2^-2 * (4/3), so the 24-bit significand is 2^25 / 3.
    #   2^25 = 3 * 0xAAAAAA + 2, so the discarded tail is 2/3 ULP.
    #   The tail is above half an ULP: nearest is 0xAAAAAB, not 0xAAAAAA.
    #   Biased exponent 127 - 2 = 0x7D, which packs to 0x3EAAAAAB.
    expected_result = 0x3EAAAAAB
    truncated_result = 0x3EAAAAAA
    expected_flags = 0x01  # NV=0, DZ=0, OF=0, UF=0, NX=1

    # Drive every input to a known value while reset is asserted.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = op_fdiv
    dut.rm.value = rm_rne
    dut.fs1.value = 0x00000000
    dut.fs2.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset across a rising edge, then release it away from any edge.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Leave one idle edge, then present the request between rising edges.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.fs1.value = dividend
    dut.fs2.value = divisor
    dut.start.value = 1

    # Acceptance edge E0; withdraw the request before the next rising edge.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.start.value = 0

    # Support condition: done must rise after one of the edges E1 to E64.
    completed = False
    for _ in range(max_edges):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            completed = True
            break

    assert completed, (
        f"FDIV.S 0x{dividend:08X} / 0x{divisor:08X}: expected done = 1 within "
        f"{max_edges} edges after acceptance, observed done = 0 throughout"
    )

    # Still inside the completion cycle, where result and flags are valid.
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)

    assert observed_result == expected_result, (
        f"FDIV.S 0x{dividend:08X} / 0x{divisor:08X} RNE: expected result "
        f"0x{expected_result:08X} (truncated quotient would be "
        f"0x{truncated_result:08X}), observed 0x{observed_result:08X}"
    )
    assert observed_flags == expected_flags, (
        f"FDIV.S 0x{dividend:08X} / 0x{divisor:08X} RNE: expected flags "
        f"0x{expected_flags:02X} (only NX), observed 0x{observed_flags:02X}"
    )

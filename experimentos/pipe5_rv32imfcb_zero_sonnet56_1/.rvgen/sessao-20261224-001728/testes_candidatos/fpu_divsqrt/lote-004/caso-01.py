import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_fdiv_finite_by_positive_zero_gives_infinity_with_dz(dut):
    """FDIV.S of a positive normal number by +0 returns +inf with only DZ set."""
    fdiv_op = 0x07
    dividend = 0x3F800000
    divisor = 0x00000000
    expected_result = 0x7F800000
    expected_flags = 0x08  # NV=0, DZ=1, OF=0, UF=0, NX=0
    max_latency = 80

    # Known input values and asynchronous reset before the clock starts.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = fdiv_op
    dut.a.value = dividend
    dut.b.value = divisor
    await Timer(1, unit="ns")

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    # Release reset away from the rising edge and let one idle edge pass.
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = (int(dut.busy.value), int(dut.done.value))
    assert observed == (0, 0), (
        f"idle after reset: expected (busy, done) = (0, 0), observed {observed}"
    )

    # Present the request; it is accepted at the next rising edge (E0).
    await FallingEdge(dut.clk)
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    early_done = int(dut.done.value)
    assert early_done == 0, (
        f"just after acceptance: expected done = 0, observed {early_done}"
    )

    # Inputs stay stable until done. Only the upper latency bound applies.
    latency = None
    for edge in range(1, max_latency + 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            latency = edge
            break

    assert latency is not None, (
        f"expected done = 1 within {max_latency} cycles of acceptance, "
        f"observed done = {int(dut.done.value)}, busy = {int(dut.busy.value)}"
    )

    # All observations below belong to the single completion cycle.
    busy = int(dut.busy.value)
    assert busy == 0, f"completion cycle: expected busy = 0, observed {busy}"

    special = int(dut.special.value)
    assert special == 1, f"completion cycle: expected special = 1, observed {special}"

    result = int(dut.special_result.value)
    assert result == expected_result, (
        f"special_result: expected 0x{expected_result:08X} (+infinity), "
        f"observed 0x{result:08X}"
    )

    flags = int(dut.special_flags.value)
    assert flags == expected_flags, (
        f"special_flags: expected 0x{expected_flags:02X} (DZ only), "
        f"observed 0x{flags:02X}"
    )

    sign = int(dut.sign.value)
    assert sign == 0, f"special form: expected sign = 0, observed {sign}"

    exp = int(dut.exp.value)
    assert exp == 0, f"special form: expected exp = 0x000, observed 0x{exp:03X}"

    mant = int(dut.mant.value)
    assert mant == 0, (
        f"special form: expected mant = 0x0000000, observed 0x{mant:07X}"
    )

    dut.start.value = 0

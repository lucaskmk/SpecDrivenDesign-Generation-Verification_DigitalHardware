import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_fadd_infinite_operand_reports_signed_infinity(dut):
    """FADD of -infinity and a finite normal value reports -infinity as special."""
    fadd_op = 0x00
    rm_rne = 0x0
    neg_infinity = 0xFF800000
    finite_normal = 0x40400000  # 3.0
    max_wait_edges = 10

    # Drive every input to a known value while in reset.
    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = fadd_op
    dut.rm.value = rm_rne
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.c.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Reset across a rising edge, then release away from the sampling edge.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    idle = (int(dut.busy.value), int(dut.done.value))
    assert idle == (0, 0), f"before start expected (busy, done) = (0, 0), observed {idle}"

    # Request one FADD with a single-cycle start pulse.
    await FallingEdge(dut.clk)
    dut.a.value = neg_infinity
    dut.b.value = finite_normal
    dut.start.value = 1

    await RisingEdge(dut.clk)  # E0: acceptance edge
    await FallingEdge(dut.clk)
    dut.start.value = 0

    # Bounded wait for the done cycle.
    for _ in range(max_wait_edges):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            break
    else:
        assert False, (
            f"expected done = 1 within {max_wait_edges} rising edges after acceptance, "
            f"observed done = {int(dut.done.value)}"
        )

    special = int(dut.special.value)
    assert special == 1, f"during done expected special = 1, observed {special}"

    result = int(dut.special_result.value)
    assert result == neg_infinity, (
        f"during done expected special_result = 0x{neg_infinity:08X}, "
        f"observed 0x{result:08X}"
    )

    flags = int(dut.special_flags.value)
    assert flags == 0x00, (
        f"during done expected special_flags = 0x00, observed 0x{flags:02X}"
    )

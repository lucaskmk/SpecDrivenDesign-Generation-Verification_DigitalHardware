import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_single_operation_follows_fixed_busy_done_timing(dut):
    """One accepted FADD: busy for five cycles, done for one cycle, then idle."""

    def check_handshake(expected, when):
        observed = (int(dut.busy.value), int(dut.done.value))
        assert observed == expected, (
            f"{when}: expected (busy, done) = {expected}, observed {observed}"
        )

    def check_result(when):
        special = int(dut.special.value)
        assert special == 0, f"{when}: expected special = 0, observed {special}"

        flags = int(dut.special_flags.value)
        assert flags == 0x00, (
            f"{when}: expected special_flags = 0x00, observed 0x{flags:02X}"
        )

        sign = int(dut.sign.value)
        assert sign == 0, f"{when}: expected sign = 0, observed {sign}"

        exp = int(dut.exp.value)
        assert exp == 0x080, (
            f"{when}: expected exp = 0x080, observed 0x{exp:03X}"
        )

        mant = int(dut.mant.value)
        assert mant == 0x7800000, (
            f"{when}: expected mant = 0x7800000, observed 0x{mant:07X}"
        )

    # Known values on every input before the clock starts.
    dut.rst.value = 1
    dut.start.value = 0
    dut.fp_op.value = 0x00  # FADD
    dut.rm.value = 0x0  # round to nearest even
    dut.a.value = 0x3FC00000  # 1.5
    dut.b.value = 0x40100000  # 2.25
    dut.c.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Apply reset across two edges, then release it away from a rising edge.
    for _ in range(2):
        await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # One full idle cycle before the request.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_handshake((0, 0), "idle after reset release")

    # Single-cycle start pulse; E0 is the next rising edge.
    await FallingEdge(dut.clk)
    check_handshake((0, 0), "idle before the request")
    dut.start.value = 1
    await Timer(1, unit="ns")
    check_handshake((0, 0), "start asserted, before accepting edge E0")

    # Expected (busy, done) during the cycle that follows each edge E0..E8.
    timeline = [
        (1, 0),  # after E0
        (1, 0),  # after E1
        (1, 0),  # after E2
        (1, 0),  # after E3
        (1, 0),  # after E4
        (0, 1),  # after E5: the single done cycle
        (0, 0),  # after E6
        (0, 0),  # after E7
        (0, 0),  # after E8
    ]

    for edge, expected in enumerate(timeline):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        check_handshake(expected, f"early in the cycle after E{edge}")
        if expected == (0, 1):
            check_result(f"early in the done cycle after E{edge}")

        await FallingEdge(dut.clk)
        check_handshake(expected, f"late in the cycle after E{edge}")
        if expected == (0, 1):
            check_result(f"late in the done cycle after E{edge}")

        if edge == 0:
            # End the pulse; all other inputs stay unchanged.
            dut.start.value = 0

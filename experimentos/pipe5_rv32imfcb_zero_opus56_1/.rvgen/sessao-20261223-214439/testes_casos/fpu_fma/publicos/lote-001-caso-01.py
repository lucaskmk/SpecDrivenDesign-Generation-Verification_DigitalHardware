import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


CLOCK_PERIOD_NS = 10
MAX_LATENCY_EDGES = 16

FP_OP_FADD = 0x0
RM_RNE = 0x0


async def edge_and_settle(dut):
    """Wait for a rising clock edge and let the registered outputs settle."""
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")


@cocotb.test()
async def test_fadd_exact_positive_normals(dut):
    """FADD of two positive normals with an exact sum gives that sum, no flags."""
    fs1 = 0x40000000  # 2.0
    fs2 = 0x40400000  # 3.0
    fs3 = 0x41200000  # 10.0, not used by FADD
    expected_result = 0x40A00000  # 5.0, exactly representable
    expected_flags = 0x00

    # Drive every input to a known value while reset is asserted.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = FP_OP_FADD
    dut.rm.value = RM_RNE
    dut.fs1.value = 0x00000000
    dut.fs2.value = 0x00000000
    dut.fs3.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, CLOCK_PERIOD_NS, unit="ns").start())

    await edge_and_settle(dut)
    await edge_and_settle(dut)

    # Release reset away from the rising edge and stay Idle for one edge.
    dut.rst.value = 0
    await edge_and_settle(dut)

    # Present a single request, stable before the accepting edge.
    dut.fp_op.value = FP_OP_FADD
    dut.rm.value = RM_RNE
    dut.fs1.value = fs1
    dut.fs2.value = fs2
    dut.fs3.value = fs3
    dut.start.value = 1
    await edge_and_settle(dut)
    dut.start.value = 0

    # Support check: the request was accepted.
    observed_busy = int(dut.busy.value)
    assert observed_busy == 1, (
        f"FADD request not accepted: expected busy=1, observed busy={observed_busy}"
    )

    # Support check: done arrives within the contractual bound.
    # The accepting edge itself is not counted.
    completed = False
    for _ in range(MAX_LATENCY_EDGES):
        await edge_and_settle(dut)
        if int(dut.done.value) == 1:
            completed = True
            break

    assert completed, (
        f"FADD did not complete: expected done=1 within {MAX_LATENCY_EDGES} "
        "rising edges after acceptance, observed done=0"
    )

    # Focal check: exact sum and no exception flags in the done cycle.
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)

    assert observed_result == expected_result, (
        f"FADD fs1=0x{fs1:08X} fs2=0x{fs2:08X} fs3=0x{fs3:08X} rm=RNE: "
        f"expected result=0x{expected_result:08X}, "
        f"observed result=0x{observed_result:08X}"
    )
    assert observed_flags == expected_flags, (
        f"FADD fs1=0x{fs1:08X} fs2=0x{fs2:08X} fs3=0x{fs3:08X} rm=RNE: "
        f"expected flags=0x{expected_flags:02X}, "
        f"observed flags=0x{observed_flags:02X}"
    )

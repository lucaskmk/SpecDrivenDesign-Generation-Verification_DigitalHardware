import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


CLOCK_PERIOD_NS = 10
MAX_LATENCY_EDGES = 16

FP_OP_FMUL = 0x2
RM_RNE = 0x0

FS1_TWO = 0x40000000
FS2_THREE = 0x40400000
FS3_TEN = 0x41200000

# 2.0 * 3.0 = 6.0 exactly, taken as a literal from the contract.
EXPECTED_RESULT = 0x40C00000
EXPECTED_FLAGS = 0x00


@cocotb.test()
async def test_fmul_exact_product(dut):
    """FMUL returns the exact product of fs1 and fs2 without flags."""
    # Drive every input to a known value while reset is asserted.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = FP_OP_FMUL
    dut.rm.value = RM_RNE
    dut.fs1.value = FS1_TWO
    dut.fs2.value = FS2_THREE
    dut.fs3.value = FS3_TEN

    cocotb.start_soon(Clock(dut.clk, CLOCK_PERIOD_NS, unit="ns").start())

    # Release reset away from the active clock edge.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Present one start pulse with stable inputs around the accepting edge.
    await FallingEdge(dut.clk)
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed_busy = int(dut.busy.value)
    assert observed_busy == 1, (
        f"FMUL acceptance: expected busy=1, observed busy={observed_busy}"
    )

    dut.start.value = 0

    # The accepting edge is not counted in the latency bound.
    completed = False
    for _ in range(MAX_LATENCY_EDGES):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            completed = True
            break

    assert completed, (
        f"FMUL completion: expected done=1 within {MAX_LATENCY_EDGES} edges "
        "after the accepting edge, observed done=0 throughout"
    )

    # Still inside the done cycle: result and flags are valid here.
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)

    assert observed_result == EXPECTED_RESULT, (
        f"FMUL fs1=0x{FS1_TWO:08X} fs2=0x{FS2_THREE:08X} "
        f"fs3=0x{FS3_TEN:08X}: expected result=0x{EXPECTED_RESULT:08X}, "
        f"observed result=0x{observed_result:08X}"
    )
    assert observed_flags == EXPECTED_FLAGS, (
        f"FMUL fs1=0x{FS1_TWO:08X} fs2=0x{FS2_THREE:08X}: "
        f"expected flags=0x{EXPECTED_FLAGS:02X}, "
        f"observed flags=0x{observed_flags:02X}"
    )

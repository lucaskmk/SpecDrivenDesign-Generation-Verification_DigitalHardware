import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def check_scalar(signal, expected, label):
    observed = int(signal.value)
    assert observed == expected, (
        f"{label}: expected {expected}, observed {observed}"
    )


def check_vector(signal, expected, label):
    observed = int(signal.value)
    assert observed == expected, (
        f"{label}: expected 0x{expected:X}, observed 0x{observed:X}"
    )


def check_state(dut, ready, busy, done, label):
    check_scalar(dut.ready, ready, f"{label}: ready")
    check_scalar(dut.busy, busy, f"{label}: busy")
    check_scalar(dut.done, done, f"{label}: done")


async def tick(dut):
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")


@cocotb.test()
async def zero_operand_regression(dut):
    # The reported syntax error is a compile-time failure: compilation must
    # succeed before Cocotb can run. These cases exercise the affected
    # operand-zero classifications through the public interface.
    dut.rst.value = 1
    dut.start.value = 0
    dut.consume.value = 0
    dut.operation.value = 0x0C
    dut.operand1.value = 0x00000000
    dut.operand2.value = 0x00000000
    dut.rounding_mode.value = 0x0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    check_state(dut, 1, 0, 0, "asynchronous reset")
    check_vector(dut.result, 0x00000000, "reset result")
    check_vector(dut.flags, 0x00, "reset flags")
    dut.rst.value = 0

    # Expected bit patterns follow directly from the specified special cases
    # and exact binary32 values; flags are per request.
    cases = [
        ("positive zero divided by zero",
         0x0C, 0x00000000, 0x00000000, 0x7FC00000, 0x10),
        ("negative zero divided by positive zero",
         0x0C, 0x80000000, 0x00000000, 0x7FC00000, 0x10),
        ("positive finite divided by negative zero",
         0x0C, 0x3F800000, 0x80000000, 0xFF800000, 0x08),
        ("negative finite divided by negative zero",
         0x0C, 0xBF800000, 0x80000000, 0x7F800000, 0x08),
        ("infinity divided by zero",
         0x0C, 0x7F800000, 0x00000000, 0x7F800000, 0x00),
        ("negative zero divided by finite",
         0x0C, 0x80000000, 0x40000000, 0x80000000, 0x00),
        ("positive zero divided by negative finite",
         0x0C, 0x00000000, 0xC0000000, 0x80000000, 0x00),
        ("smallest subnormal dividend is not zero",
         0x0C, 0x00000001, 0x3F800000, 0x00000001, 0x00),
        ("smallest subnormal divisor is not zero",
         0x0C, 0x3F800000, 0x00000001, 0x7F800000, 0x05),
        ("square root preserves negative zero and ignores signaling NaN",
         0x2C, 0x80000000, 0x7F800001, 0x80000000, 0x00),
        ("square root of positive zero",
         0x2C, 0x00000000, 0x80000000, 0x00000000, 0x00),
    ]

    previous_result = 0x00000000
    previous_flags = 0x00

    for name, operation, operand1, operand2, expected_result, expected_flags in cases:
        check_state(dut, 1, 0, 0, f"{name}: before request")
        check_vector(dut.result, previous_result, f"{name}: idle result")
        check_vector(dut.flags, previous_flags, f"{name}: idle flags")

        dut.operation.value = operation
        dut.operand1.value = operand1
        dut.operand2.value = operand2
        dut.rounding_mode.value = 0x0
        dut.start.value = 1
        # Consume is ignored in idle and on the completion edge.
        dut.consume.value = 1
        await tick(dut)

        check_state(dut, 0, 1, 0, f"{name}: accepted")
        check_vector(dut.result, previous_result, f"{name}: accepted result")
        check_vector(dut.flags, previous_flags, f"{name}: accepted flags")

        # Change every request field while busy; the accepted values must be
        # retained. Keep consume asserted through the completion edge.
        dut.start.value = 0
        dut.operation.value = 0x2C
        dut.operand1.value = 0x40800000
        dut.operand2.value = 0x7FC00001
        dut.rounding_mode.value = 0x4

        completed = False
        for cycle in range(1, 257):
            await tick(dut)
            if int(dut.done.value) == 1:
                check_state(dut, 0, 0, 1, f"{name}: completion cycle {cycle}")
                check_vector(dut.result, expected_result, f"{name}: result")
                check_vector(dut.flags, expected_flags, f"{name}: flags")
                completed = True
                break

            check_state(dut, 0, 1, 0, f"{name}: busy cycle {cycle}")
            check_vector(dut.result, previous_result, f"{name}: retained result")
            check_vector(dut.flags, previous_flags, f"{name}: retained flags")

        assert completed, f"{name}: expected completion within 256 edges, observed timeout"

        # A pending result is stable and ignores start.
        dut.consume.value = 0
        dut.start.value = 1
        dut.operation.value = 0x0C
        dut.operand1.value = 0x40000000
        dut.operand2.value = 0x3F800000
        dut.rounding_mode.value = 0x0
        for pending_cycle in range(2):
            await tick(dut)
            check_state(dut, 0, 0, 1, f"{name}: pending {pending_cycle}")
            check_vector(dut.result, expected_result, f"{name}: pending result")
            check_vector(dut.flags, expected_flags, f"{name}: pending flags")

        # Held-high start cannot accept a request on the consumption edge.
        dut.consume.value = 1
        await tick(dut)
        check_state(dut, 1, 0, 0, f"{name}: consumed")
        check_vector(dut.result, expected_result, f"{name}: consumed result")
        check_vector(dut.flags, expected_flags, f"{name}: consumed flags")

        dut.start.value = 0
        dut.consume.value = 0
        previous_result = expected_result
        previous_flags = expected_flags

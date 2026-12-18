import struct

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def binary32_division_reference(a_bits, b_bits):
    """Compute a binary32 quotient using Python's IEEE-754 float conversion."""
    a = struct.unpack(">f", struct.pack(">I", a_bits))[0]
    b = struct.unpack(">f", struct.pack(">I", b_bits))[0]
    quotient = a / b
    return struct.unpack(">I", struct.pack(">f", quotient))[0]


@cocotb.test()
async def exact_finite_division_result(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.start.value = 0
    dut.sqrt_mode.value = 0
    dut.rm.value = 0x0
    dut.operand_a.value = 0x00000000
    dut.operand_b.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    assert (
        int(dut.busy.value),
        int(dut.done.value),
        int(dut.result.value),
        int(dut.flags.value),
    ) == (0, 0, 0x00000000, 0x00), "Reset outputs should be idle and zero"

    dut.rst.value = 0
    await Timer(1, unit="ns")

    operand_a = 0x40C00000  # 6.0
    operand_b = 0x40000000  # 2.0
    expected_result = binary32_division_reference(operand_a, operand_b)

    dut.sqrt_mode.value = 0
    dut.rm.value = 0x0  # RNE
    dut.operand_a.value = operand_a
    dut.operand_b.value = operand_b
    dut.start.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    assert int(dut.busy.value) == 1, "Accepted division should assert busy"
    assert int(dut.done.value) == 0, "Division should not be done on its acceptance edge"

    completed = False
    for _ in range(40):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        busy = int(dut.busy.value)
        done = int(dut.done.value)
        assert not (busy and done), "busy and done must never be high together"

        if done:
            assert busy == 0, "busy should be low when division completes"
            completed = True
            break

    assert completed, "Division did not complete within 40 rising edges"
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)

    assert observed_result == expected_result, (
        f"Expected binary32 result 0x{expected_result:08X}, "
        f"observed 0x{observed_result:08X}"
    )
    assert observed_flags == 0x00, (
        f"Expected no exception flags (0x00), observed 0x{observed_flags:02X}"
    )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_remu_selects_remainder(dut):
    """The selector captured for REMU delivers the remainder, not the quotient."""
    FUNCT3_DIVU = 0x5
    FUNCT3_REMU = 0x7
    DIVIDEND = 0x00000064
    DIVISOR = 0x00000007
    MAX_WAIT_CYCLES = 40

    # Both operands are unsigned and the divisor is nonzero, so Python's
    # integer operators match the ISA definition here.
    expected_remainder = DIVIDEND % DIVISOR
    quotient = DIVIDEND // DIVISOR
    assert expected_remainder not in (0, quotient), (
        "test operands must give a nonzero remainder different from the quotient"
    )

    # Drive every input to a known value while reset is asserted.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.funct3.value = FUNCT3_DIVU
    dut.op_a.value = 0x00000000
    dut.op_b.value = 0x00000001
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset away from the active edge.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Present one REMU request, sampled at the next rising edge.
    await FallingEdge(dut.clk)
    dut.funct3.value = FUNCT3_REMU
    dut.op_a.value = DIVIDEND
    dut.op_b.value = DIVISOR
    dut.start.value = 1
    await RisingEdge(dut.clk)

    # Remove the request after acceptance and replace the captured inputs.
    # The replacements select the quotient, and neither their quotient (11)
    # nor their remainder (4) matches the expected result.
    await Timer(1, unit="ns")
    dut.start.value = 0
    dut.funct3.value = FUNCT3_DIVU
    dut.op_a.value = 0x0000003B
    dut.op_b.value = 0x00000005

    # Wait for completion with a bound; sample after outputs settle.
    done_seen = False
    for _ in range(MAX_WAIT_CYCLES):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            done_seen = True
            break

    assert done_seen, (
        f"REMU 0x{DIVIDEND:08X} by 0x{DIVISOR:08X}: expected done = 1 within "
        f"{MAX_WAIT_CYCLES} cycles after acceptance, observed done = 0 throughout"
    )

    # Focal witness: result is meaningful only while done is high.
    observed = int(dut.result.value)
    assert observed == expected_remainder, (
        f"REMU 0x{DIVIDEND:08X} by 0x{DIVISOR:08X}: expected remainder "
        f"0x{expected_remainder:08X}, observed 0x{observed:08X} "
        f"(the unsigned quotient would be 0x{quotient:08X})"
    )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_div_unit_div_op_decoding(dut):
    """Verify div_op decoding across DIV, DIVU, REM, and REMU on a single fixed operand pair."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dividend_val = 0xFFFFFFF9
    divisor_val = 0x00000002

    dut.rst.value = 1
    dut.start.value = 0
    dut.div_op.value = 0x0
    dut.dividend.value = dividend_val
    dut.divisor.value = divisor_val
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    cases = [
        (0x0, "DIV", 0xFFFFFFFD),
        (0x1, "DIVU", 0x7FFFFFFC),
        (0x2, "REM", 0xFFFFFFFF),
        (0x3, "REMU", 0x00000001),
    ]

    for op_code, op_name, expected in cases:
        dut.div_op.value = op_code
        dut.dividend.value = dividend_val
        dut.divisor.value = divisor_val
        dut.start.value = 1
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        dut.start.value = 0

        for _ in range(40):
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")
            if int(dut.done.value) == 1:
                break

        done_val = int(dut.done.value)
        assert done_val == 1, (
            f"{op_name} (div_op=0x{op_code:X}) expected done=1 upon completion, "
            f"got done={done_val}"
        )

        observed = int(dut.result.value)
        assert observed == expected, (
            f"{op_name} (div_op=0x{op_code:X}) expected result 0x{expected:08X}, "
            f"got 0x{observed:08X}"
        )

        # Allow the 1-cycle done pulse to clear to idle before starting the next operation
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

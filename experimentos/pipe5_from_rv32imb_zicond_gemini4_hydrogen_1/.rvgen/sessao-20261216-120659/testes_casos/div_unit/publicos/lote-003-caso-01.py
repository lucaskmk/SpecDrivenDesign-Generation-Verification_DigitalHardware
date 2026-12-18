import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


async def run_div_transaction(dut, div_op, op_name, dividend, divisor):
    busy_before = int(dut.busy.value)
    done_before = int(dut.done.value)
    assert busy_before == 0 and done_before == 0, (
        f"Expected idle state (busy=0, done=0) before {op_name} (div_op=0x{div_op:01X}), "
        f"got busy={busy_before}, done={done_before}"
    )

    dut.div_op.value = div_op
    dut.dividend.value = dividend
    dut.divisor.value = divisor
    dut.start.value = 1

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    for _ in range(32):
        await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    done_val = int(dut.done.value)
    assert done_val == 1, (
        f"Expected done=1 upon completion of {op_name} (div_op=0x{div_op:01X}), "
        f"got done={done_val}"
    )

    observed_result = int(dut.result.value)

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    return observed_result


@cocotb.test()
async def test_div_unit_div_by_zero(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.start.value = 0
    dut.div_op.value = 0x0
    dut.dividend.value = 0x00000000
    dut.divisor.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    dividend = 0x12345678
    divisor = 0x00000000

    cases = [
        (0x0, "DIV", 0xFFFFFFFF),
        (0x1, "DIVU", 0xFFFFFFFF),
        (0x2, "REM", dividend),
        (0x3, "REMU", dividend),
    ]

    for div_op, op_name, expected in cases:
        observed = await run_div_transaction(dut, div_op, op_name, dividend, divisor)
        assert observed == expected, (
            f"Division by zero mismatch for {op_name} (div_op=0x{div_op:01X}, "
            f"dividend=0x{dividend:08X}, divisor=0x{divisor:08X}): "
            f"expected 0x{expected:08X}, got 0x{observed:08X}"
        )

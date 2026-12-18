import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


async def _run_div_op(dut, op_name, div_op, dividend, divisor, expected_result):
    busy_val = int(dut.busy.value)
    done_val = int(dut.done.value)
    assert busy_val == 0 and done_val == 0, (
        f"{op_name}: expected idle (busy=0, done=0) before launch, "
        f"got busy={busy_val}, done={done_val}"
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
    busy_val = int(dut.busy.value)
    observed = int(dut.result.value)

    assert done_val == 1, f"{op_name}: expected done=1 upon completion, got {done_val}"
    assert busy_val == 0, f"{op_name}: expected busy=0 upon completion, got {busy_val}"
    assert observed == expected_result, (
        f"{op_name} (0x{dividend:08X}, 0x{divisor:08X}): "
        f"expected result 0x{expected_result:08X}, got 0x{observed:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    busy_val = int(dut.busy.value)
    done_val = int(dut.done.value)
    assert busy_val == 0 and done_val == 0, (
        f"{op_name}: expected return to idle (busy=0, done=0), "
        f"got busy={busy_val}, done={done_val}"
    )


@cocotb.test()
async def test_div_unit_signed_overflow_boundary(dut):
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

    cases = [
        ("DIV", 0x0, 0x80000000, 0xFFFFFFFF, 0x80000000),
        ("DIVU", 0x1, 0x80000000, 0xFFFFFFFF, 0x00000000),
        ("REM", 0x2, 0x80000000, 0xFFFFFFFF, 0x00000000),
        ("REMU", 0x3, 0x80000000, 0xFFFFFFFF, 0x80000000),
    ]

    for op_name, div_op, dividend, divisor, expected_result in cases:
        await _run_div_op(dut, op_name, div_op, dividend, divisor, expected_result)

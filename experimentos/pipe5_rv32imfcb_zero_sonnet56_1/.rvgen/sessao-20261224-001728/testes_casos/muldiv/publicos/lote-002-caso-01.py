import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_mulhu_returns_upper_product_word(dut):
    """MULHU presents bits [63:32] of the unsigned product in its done cycle."""
    op_mulhu = 0x3
    operand_a = 0x7FFFABCD
    operand_b = 0x6DCBA987
    max_latency = 2

    # Independent integer reference model (unsigned 64-bit product).
    product = operand_a * operand_b
    expected = (product >> 32) & 0xFFFFFFFF
    low_word = product & 0xFFFFFFFF
    assert operand_a < 0x80000000 and operand_b < 0x80000000, "operands must have MSB clear"
    assert expected != 0 and expected != low_word, (
        f"weak stimulus: upper 0x{expected:08X}, lower 0x{low_word:08X}"
    )

    def check_flags(where, busy, done):
        observed = (int(dut.busy.value), int(dut.done.value))
        assert observed == (busy, done), (
            f"{where}: expected (busy, done) = ({busy}, {done}), observed {observed}"
        )

    # Known inputs and reset to idle.
    dut.rst.value = 1
    dut.start.value = 0
    dut.op.value = 0x0
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # One MULHU request, driven away from the accepting edge.
    dut.op.value = op_mulhu
    dut.a.value = operand_a
    dut.b.value = operand_b
    dut.start.value = 1
    await Timer(1, unit="ns")
    check_flags("idle before acceptance", 0, 0)

    await RisingEdge(dut.clk)  # E0, the accepting edge
    await Timer(1, unit="ns")
    dut.start.value = 0

    # Wait for done within the multiply latency bound.
    cycle = 1
    while int(dut.done.value) == 0:
        check_flags(f"cycle {cycle} before done", 1, 0)
        assert cycle < max_latency, f"done did not appear within {max_latency} cycles"
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        cycle += 1

    check_flags(f"done cycle {cycle}", 0, 1)
    observed_result = int(dut.result.value)
    assert observed_result == expected, (
        f"MULHU(0x{operand_a:08X}, 0x{operand_b:08X}): expected 0x{expected:08X}, "
        f"observed 0x{observed_result:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    check_flags("cycle after done", 0, 0)

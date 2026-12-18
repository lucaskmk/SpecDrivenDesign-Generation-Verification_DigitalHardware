import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_fpu_div_sqrt_reset_smoke(dut):
    """Smoke test: verify asynchronous reset clears result to 0x00000000."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.start.value = 0
    dut.is_sqrt.value = 0
    dut.a.value = 0x3F800000
    dut.b.value = 0x40000000
    dut.rm.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0x00000000, (
        f"Expected result 0x00000000 during asynchronous reset, got 0x{observed:08X}"
    )

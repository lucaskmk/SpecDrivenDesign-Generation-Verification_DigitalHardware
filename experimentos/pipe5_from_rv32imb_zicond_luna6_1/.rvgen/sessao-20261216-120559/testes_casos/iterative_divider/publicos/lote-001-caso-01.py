import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def unsigned_quotient_uses_unsigned_operands(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst.value = 1
    dut.start.value = 0
    dut.signed_mode.value = 0
    dut.remainder_mode.value = 0
    dut.dividend.value = 0xFFFFFFF9
    dut.divisor.value = 0x00000002
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    completion = None
    for _ in range(32):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            completion = int(dut.result.value)
            break

    assert completion == 0x7FFFFFFC, (
        "Expected unsigned 0xFFFFFFF9 / 0x00000002 to complete with "
        "0x7FFFFFFC; "
        f"observed result at completion={completion!r}"
    )

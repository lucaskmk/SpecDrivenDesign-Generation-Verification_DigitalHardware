import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_pc_reg_reset_priority(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.next_pc.value = 0xDEADBEEF

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")

    expected = 0x00000000
    for cycle in range(2):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        observed = int(dut.pc.value)
        assert observed == expected, (
            f"Cycle {cycle}: expected pc=0x{expected:08X} while rst=1 "
            f"and next_pc=0xDEADBEEF, got 0x{observed:08X}"
        )

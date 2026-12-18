import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_cpu_async_reset_instr_addr(dut):
    """Verify asynchronous reset forces instr_addr to 0x00000000."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"Expected instr_addr=0x00000000 during rst=1, got 0x{observed:08X}"
    )

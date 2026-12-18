import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_pc_to_zero(dut):
    """Asynchronous reset must drive instr_addr to 0x00000000 without a clock edge."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value.
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # Reset is asynchronous: no rising edge is required before observing it.
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 while rst=1, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

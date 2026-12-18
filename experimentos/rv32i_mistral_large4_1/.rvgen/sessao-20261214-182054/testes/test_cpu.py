import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def reset_forces_instr_addr_to_zero(dut):
    # Drive every input to a known value; clk is driven by the single Clock.
    dut.rst.value = 1
    dut.instr_data.value = 0xDEADBEEF
    dut.data_read_data.value = 0x12345678
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous active-high reset must force the PC output to zero.
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, observed 0x{int(dut.instr_addr.value):08X}"
    )

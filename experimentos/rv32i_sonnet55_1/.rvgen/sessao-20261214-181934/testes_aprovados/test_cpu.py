import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_cpu_reset_forces_instr_addr_zero(dut):
    """Smoke test: asserting rst forces instr_addr to 0x00000000 without a clock edge."""
    # Drive every input to a known value (clk held constant, no edge is generated).
    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = 0x00000013  # NOP (addi x0, x0, 0)
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Assert asynchronous reset and let combinational outputs settle.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"instr_addr during reset: expected 0x00000000, observed 0x{observed:08X}"
    )

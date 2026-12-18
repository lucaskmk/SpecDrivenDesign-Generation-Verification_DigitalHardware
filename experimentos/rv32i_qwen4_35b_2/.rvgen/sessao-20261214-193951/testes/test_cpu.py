import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_instr_addr_zero(dut):
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # rst is asynchronous and level-sensitive: no rising edge is applied.
    await Timer(1, unit="ns")

    # Reset-to-output relation: while rst = '1', instr_addr = 0x00000000.
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr = 0x00000000 under reset, observed 0x{observed:08X}"
    )

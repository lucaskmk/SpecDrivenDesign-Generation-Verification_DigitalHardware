import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_instr_addr_to_zero(dut):
    # Reset-to-output relation only: while rst = '1' (asynchronous, active high),
    # the public fetch address must read 0x00000000 with no clock edge applied.
    # Every input port is driven to a known value first.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x0000006F  # jal x0, 0 (non-trapping word at address 0)
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr = 0x00000000 while rst = 1, observed 0x{observed:08X}"
    )

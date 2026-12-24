import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_drives_instr_addr_to_zero(dut):
    """Asynchronous reset forces the fetch address to zero without a clock edge."""
    dut.clk.value = 0
    dut.instr_data.value = 0x00000013  # addi x0, x0, 0
    dut.data_read_data.value = 0x00000000
    dut.rst.value = 1

    await Timer(1, unit="ns")

    assert dut.instr_addr.value == 0x00000000, (
        f"instr_addr during reset: expected 0x00000000, got {dut.instr_addr.value}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_sets_pc_zero(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr 0x00000000 after async reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

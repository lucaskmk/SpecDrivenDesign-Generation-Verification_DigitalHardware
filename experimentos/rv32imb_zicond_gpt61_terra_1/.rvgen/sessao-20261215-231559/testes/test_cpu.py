import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_pc(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")
    observed = dut.instr_addr.value
    assert observed.is_resolvable and int(observed) == 0x00000000, (
        f"Expected instr_addr 0x00000000 during reset, observed {observed}"
    )

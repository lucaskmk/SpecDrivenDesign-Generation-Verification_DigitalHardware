import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_compressed_addi_is_legal(dut):
    dut.instr_in.value = 0x00000505  # C.ADDI x10, 1
    await Timer(1, unit="ns")

    observed = int(dut.illegal.value)
    assert observed == 0, f"Expected illegal=0, observed {observed}"

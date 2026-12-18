import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_compressed_addi_classification(dut):
    dut.instr_in.value = 0x00000505  # C.ADDI x10, 1
    await Timer(1, unit="ns")

    observed = int(dut.is_compressed.value)
    assert observed == 1, f"Expected is_compressed=1, observed {observed}"

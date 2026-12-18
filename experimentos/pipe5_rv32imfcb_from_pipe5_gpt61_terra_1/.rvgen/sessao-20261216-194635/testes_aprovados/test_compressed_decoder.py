import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_compressed_addi(dut):
    dut.instr_data.value = 0x00000505
    await Timer(1, unit="ns")

    observed = int(dut.expanded_instr.value)
    assert observed == 0x00150513, (
        f"Expected expanded_instr 0x00150513, observed 0x{observed:08X}"
    )

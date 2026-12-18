import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_compressed_addi(dut):
    dut.instr_in.value = 0x00000505
    await Timer(1, unit="ns")

    observed = int(dut.instr_out.value)
    assert observed == 0x00150513, (
        f"Expected instr_out=0x00150513, observed 0x{observed:08X}"
    )

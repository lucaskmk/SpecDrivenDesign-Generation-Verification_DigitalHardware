import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_addi_negative_immediate(dut):
    dut.valid.value = 1
    dut.instr.value = 0xFFF30293  # addi x5, x6, -1
    await Timer(1, unit="ns")

    observed = int(dut.immediate.value)
    assert observed == 0xFFFFFFFF, (
        f"Expected immediate 0xFFFFFFFF, observed 0x{observed:08X}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_rd_index(dut):
    """The rd output follows instr[11:7] (ADDI x5, x10, 1)."""
    dut.instr.value = 0x00150293
    await Timer(1, unit="ns")

    observed = int(dut.rd.value)
    assert observed == 0x05, (
        f"instr=0x00150293: rd expected 0x05, observed 0x{observed:02X}"
    )

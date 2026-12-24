import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_sgnj(dut):
    """SGNJ takes the magnitude from a and the sign from b."""
    dut.fp_op.value = 0x09
    dut.rm.value = 0x0
    dut.a.value = 0x3F812345
    dut.b.value = 0xC0654321
    dut.x_src.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0xBF812345, (
        f"SGNJ result: expected 0xBF812345, observed 0x{observed:08X}"
    )

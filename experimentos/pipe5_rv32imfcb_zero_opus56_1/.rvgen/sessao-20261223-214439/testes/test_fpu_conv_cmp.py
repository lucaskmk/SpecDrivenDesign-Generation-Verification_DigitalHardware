import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_fsgnj_negative_sign(dut):
    """FSGNJ.S takes the sign of fs2 and the magnitude of fs1."""
    dut.fp_op.value = 0x0
    dut.rm.value = 0x1
    dut.fs1.value = 0x4B123456
    dut.fs2.value = 0xC0ABCDEF
    dut.int_rs1.value = 0x12345678

    await Timer(1, unit="ns")

    expected = 0xCB123456
    observed = int(dut.result.value)
    assert observed == expected, (
        f"FSGNJ.S fs1=0x4B123456 fs2=0xC0ABCDEF: "
        f"expected result=0x{expected:08X}, observed 0x{observed:08X}"
    )

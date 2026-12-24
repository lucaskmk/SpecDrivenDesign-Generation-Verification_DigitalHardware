import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fsgnj_smoke(dut):
    """FSGNJ.S: magnitude of a (1.0) with sign of b (-0.0) gives -1.0, no flags."""
    dut.funct7.value = 0x10
    dut.funct3.value = 0x0
    dut.rs2_field.value = 0x00
    dut.rm.value = 0x1
    dut.a.value = 0x3F800000
    dut.b.value = 0x80000000
    dut.int_in.value = 0xC3C3C3C3

    await Timer(1, unit="ns")

    observed = (int(dut.result.value), int(dut.flags.value))
    expected = (0xBF800000, 0x00)
    assert observed == expected, (
        "FSGNJ.S a=0x3F800000 b=0x80000000: expected result=0x%08X flags=0x%02X, "
        "observed result=0x%08X flags=0x%02X"
        % (expected[0], expected[1], observed[0], observed[1])
    )

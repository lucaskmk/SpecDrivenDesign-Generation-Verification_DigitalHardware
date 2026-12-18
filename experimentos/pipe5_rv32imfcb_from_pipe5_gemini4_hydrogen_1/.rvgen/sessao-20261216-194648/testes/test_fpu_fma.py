import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fpu_fma_add_smoke(dut):
    dut.a.value = 0x3F800000
    dut.b.value = 0x40000000
    dut.c.value = 0x00000000
    dut.op.value = 0x0
    dut.rm.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0x40400000, f"FADD.S result mismatch: expected 0x40400000, got 0x{observed:08X}"

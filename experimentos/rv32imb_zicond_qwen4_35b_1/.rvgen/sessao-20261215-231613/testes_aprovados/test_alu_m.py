import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_m_mul(dut):
    # alu_m is fully combinational: drive all inputs to known values,
    # let the result settle, then check one direct input->output relation.
    # Ports used: a, b, funct3 (inputs), result (output) -- all declared.
    dut.a.value = 0x00000007
    dut.b.value = 0xFFFFFFFD
    dut.funct3.value = 0x0  # MUL: low 32 bits of the 32x32 product
    await Timer(1, unit="ns")
    # 7 * 0xFFFFFFFD mod 2^32 = 0xFFFFFFEB (-21).
    assert dut.result.value.integer == 0xFFFFFFEB, (
        f"expected 0xFFFFFFEB, got 0x{dut.result.value.integer:08X}"
    )

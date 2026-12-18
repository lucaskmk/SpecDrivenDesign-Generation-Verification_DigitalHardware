import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_less_signed(dut):
    # rv32_alu is purely combinational: no reset, clock, or retained state.
    # Hold a single fixed operation code across both drives.
    # "0000" = add (an allocated operation code, not reserved or illegal).
    dut.operation.value = 0x0  # "0000"

    # Pair 1: operand_a carries the sign bit set against a small positive operand_b.
    # Signed interpretation: -2147483648 < 1, so less_signed must be '1'.
    dut.operand_a.value = 0x80000000
    dut.operand_b.value = 0x00000001
    await Timer(1, unit="ns")
    observed = int(dut.less_signed.value)
    assert observed == 1, f"expected less_signed=1 for signed-less pair, observed {observed}"

    # Pair 2: signed order is not less even though the unsigned order would be.
    # operand_a = 0x7FFFFFFF (positive), operand_b = 0x80000000 (negative in signed).
    # Signed: 2147483647 < -2147483648 is false, so less_signed must be '0'.
    dut.operand_a.value = 0x7FFFFFFF
    dut.operand_b.value = 0x80000000
    await Timer(1, unit="ns")
    observed = int(dut.less_signed.value)
    assert observed == 0, f"expected less_signed=0 for signed-not-less pair, observed {observed}"

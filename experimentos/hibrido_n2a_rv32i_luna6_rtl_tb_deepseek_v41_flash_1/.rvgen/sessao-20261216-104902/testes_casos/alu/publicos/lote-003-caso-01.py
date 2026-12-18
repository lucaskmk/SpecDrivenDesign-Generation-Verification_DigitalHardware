import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_xor_result(dut):
    """XOR result is the bitwise XOR of the current operands.

    The ALU is purely combinational, so the declared inputs are driven
    directly and the declared ``result`` port is observed after a short
    propagation delay. The operand pair is chosen so that its XOR is
    distinguishable from the AND and OR results of the same pair.
    """
    # Mixed-bit operand pair: XOR differs from AND and OR for this pair.
    operand_a = 0xAAAAAAAA
    operand_b = 0x0F0FF0F0

    expected_xor = operand_a ^ operand_b  # 0xA5A55A5A
    expected_and = operand_a & operand_b  # 0x0A0AA0A0
    expected_or = operand_a | operand_b   # 0xAFAFFAFA

    # Witness that the pair actually distinguishes XOR from AND and OR.
    assert expected_xor != expected_and, (
        "test setup invalid: XOR and AND results coincide for the chosen pair"
    )
    assert expected_xor != expected_or, (
        "test setup invalid: XOR and OR results coincide for the chosen pair"
    )

    # Drive every declared input to a known value, selecting XOR (0x5).
    dut.operand_a.value = operand_a
    dut.operand_b.value = operand_b
    dut.operation.value = 0x5

    # Combinational propagation only; no clock edge is involved.
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == expected_xor, (
        f"XOR expected result 0x{expected_xor:08X}, observed 0x{observed:08X}"
    )

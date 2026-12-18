import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_less_signed_true_for_distinct_positive_operands(dut):
    # rv32_alu is purely combinational: no clock, no reset.
    # Focal causal behavior: less_signed is '1' exactly when operand_a,
    # interpreted as a 32-bit two's-complement signed integer, is less
    # than operand_b interpreted the same way.
    #
    # Stimulus: select the defined ADD operation (operation = 0x0) and
    # use two distinct positive operands with operand_a < operand_b:
    #   operand_a = 0x00000005 (5)
    #   operand_b = 0x00000009 (9)
    # Both are positive under signed interpretation and distinct, so
    # the signed less-than relation holds and less_signed must be '1'.
    #
    # Drive every declared input port to a known value first so the
    # test is deterministic and independent of any prior state.
    dut.operand_a.value = 0x00000005
    dut.operand_b.value = 0x00000009
    dut.operation.value = 0x0

    # Wait for combinational propagation; no clock edge is applied.
    await Timer(1, unit="ns")

    # Observe the public comparison output after propagation.
    observed = int(dut.less_signed.value)
    assert observed == 1, (
        f"expected less_signed = 1 for signed comparison 5 < 9, "
        f"observed {observed}"
    )

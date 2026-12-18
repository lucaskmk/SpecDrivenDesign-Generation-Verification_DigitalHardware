import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def sub_underflow_wraps_modulo_2_32(dut):
    dut.operand_a.value = 0x00000000
    dut.operand_b.value = 0x00000001
    dut.alu_op.value = 0x1

    await Timer(1, unit="ns")

    observed_result = int(dut.result.value)
    assert observed_result == 0xFFFFFFFF, (
        f"SUB underflow result: expected 0xFFFFFFFF, "
        f"observed 0x{observed_result:08X}"
    )

    observed_equal = int(dut.equal.value)
    assert observed_equal == 0, (
        f"equal flag: expected 0, observed {observed_equal}"
    )

    observed_signed_less = int(dut.signed_less.value)
    assert observed_signed_less == 1, (
        f"signed_less flag: expected 1, observed {observed_signed_less}"
    )

    observed_unsigned_less = int(dut.unsigned_less.value)
    assert observed_unsigned_less == 1, (
        f"unsigned_less flag: expected 1, observed {observed_unsigned_less}"
    )

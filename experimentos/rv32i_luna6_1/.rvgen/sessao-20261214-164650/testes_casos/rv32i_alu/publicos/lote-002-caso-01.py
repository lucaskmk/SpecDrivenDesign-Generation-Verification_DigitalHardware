import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def equality_is_independent_of_operation(dut):
    dut.operand_a.value = 0x96A53CC3
    dut.operand_b.value = 0x96A53CC3
    dut.alu_op.value = 0x0  # ADD

    await Timer(1, unit="ns")
    observed_equal = int(dut.equal.value)
    assert observed_equal == 1, (
        f"Equal operands: expected equal=1, observed equal={observed_equal}"
    )

    # Change only operand_b by one bit; keep the ADD selector fixed.
    dut.operand_b.value = 0x96A53CC2

    await Timer(1, unit="ns")
    observed_equal = int(dut.equal.value)
    assert observed_equal == 0, (
        f"One-bit-different operands: expected equal=0, "
        f"observed equal={observed_equal}"
    )

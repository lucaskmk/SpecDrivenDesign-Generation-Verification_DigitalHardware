import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_control_unit_sub_alu_op(dut):
    """Smoke test: SUB (OP, funct3 0x0, instr[30]=1) must select alu_op 0x1."""
    # SUB x1, x2, x3 -> 0x403100B3
    dut.instr.value = 0x403100B3
    await Timer(1, unit="ns")

    observed = int(dut.alu_op.value)
    expected = 0x1
    assert observed == expected, (
        f"alu_op for instr 0x403100B3 (SUB): expected 0x{expected:X}, "
        f"observed 0x{observed:X}"
    )

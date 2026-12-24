import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def zero_count_of_all_zero_operand_returns_width(dut):
    """CLZ (code 24) and CTZ (code 25) of a zero operand both return 32."""
    op_clz = 0x18
    op_ctz = 0x19
    full_width = 0x00000020

    # The ALU is combinational: drive every input before the first sample.
    # Operand b is unused by unary operations and stays at a known value.
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000

    for name, code in (("CLZ", op_clz), ("CTZ", op_ctz)):
        dut.op.value = code
        await Timer(1, unit="ns")

        observed = int(dut.result.value)
        assert observed == full_width, (
            f"{name} of 0x00000000: expected 0x{full_width:08X}, "
            f"observed 0x{observed:08X}"
        )

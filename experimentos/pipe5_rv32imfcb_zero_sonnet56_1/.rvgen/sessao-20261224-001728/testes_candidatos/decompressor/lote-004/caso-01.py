import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def c_addi_negative_immediate_is_sign_extended(dut):
    """C.ADDI x10, -1 expands to addi x10, x10, -1 (sign-extended IMM6)."""
    # Golden vector: C.ADDI x10, -1 with a zero upper halfword.
    raw = 0x0000157D
    # Canonical addi x10, x10, -1: the 12-bit immediate field is 0xFFF.
    expected = (0xFFF50513, 1, 0)

    dut.raw.value = raw
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_out.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )

    assert observed == expected, (
        f"raw=0x{raw:08X}: expected (instr_out, is_compressed, illegal) = "
        f"(0x{expected[0]:08X}, {expected[1]}, {expected[2]}), observed "
        f"(0x{observed[0]:08X}, {observed[1]}, {observed[2]})"
    )

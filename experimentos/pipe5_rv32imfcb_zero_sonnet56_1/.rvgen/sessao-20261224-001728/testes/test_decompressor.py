import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_c_addi_expansion(dut):
    """C.ADDI x10, 1 expands to addi x10, x10, 1."""
    dut.raw.value = 0x00000505
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_out.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (0x00150513, 1, 0)

    assert observed == expected, (
        "raw=0x00000505: expected (instr_out, is_compressed, illegal) = "
        f"(0x{expected[0]:08X}, {expected[1]}, {expected[2]}), observed "
        f"(0x{observed[0]:08X}, {observed[1]}, {observed[2]})"
    )

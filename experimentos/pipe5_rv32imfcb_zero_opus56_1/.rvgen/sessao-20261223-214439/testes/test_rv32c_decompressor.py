import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_c_addi_expansion(dut):
    """C.ADDI x10, 1 (0x0505) expands to addi x10, x10, 1 (0x00150513)."""
    # Upper half carries unrelated bits that must not affect the expansion.
    dut.instr_in.value = 0xA5C30505
    await Timer(1, unit="ns")

    expected = 0x00150513
    observed = dut.instr_out.value
    assert observed == expected, (
        f"instr_out for instr_in=0xA5C30505: "
        f"expected 0x{expected:08X}, observed {observed}"
    )

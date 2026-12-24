import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_addi_expansion(dut):
    """C.ADDI x10, 1 (0x0505) must expand to addi x10, x10, 1 (0x00150513)."""
    # Upper half is a non-zero pattern that must be ignored for 16-bit encodings.
    dut.instr_in.value = 0xA5C30505
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_out.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (0x00150513, 1, 0)

    assert observed == expected, (
        "C.ADDI x10, 1 (instr_in=0xA5C30505): expected "
        f"instr_out=0x{expected[0]:08X}, is_compressed={expected[1]}, illegal={expected[2]}; "
        f"observed instr_out=0x{observed[0]:08X}, is_compressed={observed[1]}, illegal={observed[2]}"
    )

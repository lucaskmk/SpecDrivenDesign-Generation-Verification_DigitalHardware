import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def compressed_expansion_ignores_upper_halfword(dut):
    """A compressed instruction expands identically with a nonzero upper halfword."""
    # Golden vectors from the component contract.
    c_addi_x10_1 = 0x0505      # focal instruction, lower halfword
    c_li_x5_minus_1 = 0x52FD   # neighbouring instruction, only filler bits here
    raw = (c_li_x5_minus_1 << 16) | c_addi_x10_1

    # Canonical expansion of the lower-halfword instruction alone:
    # addi x10, x10, 1
    expected = (0x00150513, 1, 0)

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

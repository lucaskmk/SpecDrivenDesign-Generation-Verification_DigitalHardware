import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_addi_expansion(dut):
    """C.ADDI x10, 1 (0x0505) must expand to addi x10, x10, 1 (0x00150513)."""
    # Drive the only input port to a known value (upper half zero, lower half C.ADDI x10, 1)
    dut.instr_in.value = 0x00000505
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_out.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (0x00150513, 1, 0)

    assert observed == expected, (
        "C.ADDI x10, 1 (instr_in=0x00000505): expected "
        "(instr_out=0x%08X, is_compressed=%d, illegal=%d), observed "
        "(instr_out=0x%08X, is_compressed=%d, illegal=%d)"
        % (expected[0], expected[1], expected[2], observed[0], observed[1], observed[2])
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_passthrough_32bit_regression(dut):
    """Reproduce the exact failure evidence: 32-bit pass-through path.

    The original test_passthrough_32bit triggered a bound-check failure at
    c_expand.vhd:45.  This test exercises the same 32-bit classification
    and pass-through contract with a canonical RV32I NOP encoding.
    """
    dut.instr_fetch.value = 0x00000013
    await Timer(1, unit="ns")

    assert int(dut.is_compr.value) == 0, (
        f"Expected is_compr=0 for 32-bit word 0x00000013, "
        f"observed {int(dut.is_compr.value)}"
    )
    assert int(dut.illegal.value) == 0, (
        f"Expected illegal=0 for 32-bit word 0x00000013, "
        f"observed {int(dut.illegal.value)}"
    )
    assert int(dut.instr32.value) == 0x00000013, (
        f"Expected instr32=0x00000013, "
        f"observed 0x{int(dut.instr32.value):08X}"
    )


@cocotb.test()
async def test_passthrough_32bit_all_ones(dut):
    """Edge case: all-ones 32-bit word must pass through unchanged.

    0xFFFFFFFF has instr_fetch(1:0) = "11", so it is classified as a
    32-bit instruction.  The contract requires exact bit-for-bit
    reproduction with illegal='0'.
    """
    dut.instr_fetch.value = 0xFFFFFFFF
    await Timer(1, unit="ns")

    assert int(dut.is_compr.value) == 0, (
        f"Expected is_compr=0 for 0xFFFFFFFF, "
        f"observed {int(dut.is_compr.value)}"
    )
    assert int(dut.illegal.value) == 0, (
        f"Expected illegal=0 for 0xFFFFFFFF, "
        f"observed {int(dut.illegal.value)}"
    )
    assert int(dut.instr32.value) == 0xFFFFFFFF, (
        f"Expected instr32=0xFFFFFFFF, "
        f"observed 0x{int(dut.instr32.value):08X}"
    )


@cocotb.test()
async def test_passthrough_32bit_undefined_opcode(dut):
    """Edge case: 32-bit word with an undefined RV32I opcode still passes.

    0x0000002F has instr_fetch(1:0) = "11" but its opcode is not a
    defined RV32I opcode.  The contract states that c_expand performs
    no legality check on 32-bit words: illegal must remain '0' and
    instr32 must reproduce instr_fetch exactly.
    """
    dut.instr_fetch.value = 0x0000002F
    await Timer(1, unit="ns")

    assert int(dut.is_compr.value) == 0, (
        f"Expected is_compr=0 for 0x0000002F, "
        f"observed {int(dut.is_compr.value)}"
    )
    assert int(dut.illegal.value) == 0, (
        f"Expected illegal=0 for 0x0000002F (no 32-bit legality check), "
        f"observed {int(dut.illegal.value)}"
    )
    assert int(dut.instr32.value) == 0x0000002F, (
        f"Expected instr32=0x0000002F, "
        f"observed 0x{int(dut.instr32.value):08X}"
    )


@cocotb.test()
async def test_passthrough_32bit_upper_bits_preserved(dut):
    """Edge case: upper 16 bits of a 32-bit word are preserved exactly.

    0xDEAD0003 has instr_fetch(1:0) = "11" (32-bit path).  The contract
    requires that instr32 reproduces instr_fetch bit-for-bit, including
    the upper half that is ignored for compressed instructions.
    """
    dut.instr_fetch.value = 0xDEAD0003
    await Timer(1, unit="ns")

    assert int(dut.is_compr.value) == 0, (
        f"Expected is_compr=0 for 0xDEAD0003, "
        f"observed {int(dut.is_compr.value)}"
    )
    assert int(dut.illegal.value) == 0, (
        f"Expected illegal=0 for 0xDEAD0003, "
        f"observed {int(dut.illegal.value)}"
    )
    assert int(dut.instr32.value) == 0xDEAD0003, (
        f"Expected instr32=0xDEAD0003, "
        f"observed 0x{int(dut.instr32.value):08X}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_op_funct7_0x20_group(dut):
    """Witness the funct7 = 0x20 group under opcode 0x33.

    For opcode 0x33 with funct7 = 0x20, the five defined funct3 values
    select SUB, XNOR, SRA, ORN, and ANDN. Each result is distinct from the
    funct7 = 0x0000000 group and from the other funct3 values in this group.
    Operands are chosen so the five results are pairwise distinct, exposing
    any wrong selection, wrong fill bit, or wrong slice.
    """
    # Initialize every declared input port to a known value.
    # alu is fully combinational: no clock, no reset, no state.
    dut.a.value = 0x80000000
    dut.b.value = 0x00000004
    dut.pc.value = 0x00000000
    dut.opcode.value = 0x33
    dut.funct7.value = 0x20

    # SUB: funct3 = 000 selects a - b (mod 2^32).
    dut.funct3.value = 0x0
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x7FFFFFFC, (
        f"SUB: expected 0x7FFFFFFC, got 0x{int(dut.result.value):08X}"
    )

    # XNOR: funct3 = 100 selects NOT (a XOR b).
    dut.funct3.value = 0x4
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x7FFFFFFB, (
        f"XNOR: expected 0x7FFFFFFB, got 0x{int(dut.result.value):08X}"
    )

    # SRA: funct3 = 101 selects arithmetic right shift a >>> b[4:0];
    # the sign bit of a propagates into the vacated high bits.
    dut.funct3.value = 0x5
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0xF8000000, (
        f"SRA: expected 0xF8000000, got 0x{int(dut.result.value):08X}"
    )

    # ORN: funct3 = 110 selects a OR (NOT b).
    dut.funct3.value = 0x6
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0xFFFFFFFB, (
        f"ORN: expected 0xFFFFFFFB, got 0x{int(dut.result.value):08X}"
    )

    # ANDN: funct3 = 111 selects a AND (NOT b).
    dut.funct3.value = 0x7
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x80000000, (
        f"ANDN: expected 0x80000000, got 0x{int(dut.result.value):08X}"
    )

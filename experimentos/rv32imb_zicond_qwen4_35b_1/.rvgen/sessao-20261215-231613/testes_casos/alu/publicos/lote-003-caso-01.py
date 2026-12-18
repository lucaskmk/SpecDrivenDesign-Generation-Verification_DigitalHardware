import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_lui_passthrough(dut):
    """LUI (opcode 0x37) drives result directly from b, ignoring a, pc, funct3, and funct7."""
    # Initialize all declared input ports to known values.
    dut.a.value = 0x00000000
    dut.b.value = 0x00000000
    dut.pc.value = 0x00000000
    dut.opcode.value = 0x00
    dut.funct3.value = 0x0
    dut.funct7.value = 0x00
    await Timer(1, unit="ns")

    # Focal vector: LUI opcode class with a non-zero b operand and arbitrary
    # a, pc, funct3, and funct7. The result must equal b exactly.
    dut.opcode.value = 0x37
    dut.b.value = 0x0000F000
    dut.a.value = 0xDEADBEEF
    dut.pc.value = 0x00010000
    dut.funct3.value = 0x7
    dut.funct7.value = 0x7F
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x0000F000, (
        f"LUI pass-through: expected 0x0000F000, got 0x{int(dut.result.value):08X}"
    )

    # Independence from a: change a while keeping b, pc, opcode, funct3, funct7.
    dut.a.value = 0x12345678
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x0000F000, (
        f"LUI with a=0x12345678: expected 0x0000F000, got 0x{int(dut.result.value):08X}"
    )

    # Independence from pc: change pc while keeping b and other inputs.
    dut.pc.value = 0xFFFFF000
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x0000F000, (
        f"LUI with pc=0xFFFFF000: expected 0x0000F000, got 0x{int(dut.result.value):08X}"
    )

    # Independence from funct3: change funct3 while keeping b and other inputs.
    dut.funct3.value = 0x0
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x0000F000, (
        f"LUI with funct3=0x0: expected 0x0000F000, got 0x{int(dut.result.value):08X}"
    )

    # Independence from funct7: change funct7 while keeping b and other inputs.
    dut.funct7.value = 0x00
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x0000F000, (
        f"LUI with funct7=0x00: expected 0x0000F000, got 0x{int(dut.result.value):08X}"
    )

    # Result follows b: change b to a different non-zero value.
    dut.b.value = 0x80000000
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x80000000, (
        f"LUI with b=0x80000000: expected 0x80000000, got 0x{int(dut.result.value):08X}"
    )

    # Result follows b across the full unsigned range.
    dut.b.value = 0xFFFFFFFF
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0xFFFFFFFF, (
        f"LUI with b=0xFFFFFFFF: expected 0xFFFFFFFF, got 0x{int(dut.result.value):08X}"
    )

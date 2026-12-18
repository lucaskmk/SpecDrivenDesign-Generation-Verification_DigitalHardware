import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_op_selector_decoding(dut):
    """Verify alu_op decoding across all defined (0x0-0x8, 0xD, 0xF) and reserved (0x9-0xC, 0xE) encodings."""
    primary_a = 0x8000F0A5
    primary_b = 0x00000F05

    primary_cases = [
        (0x0, "ADD", 0x8000FFAA),
        (0x1, "SLL", 0x001E14A0),
        (0x2, "SLT", 0x00000001),
        (0x3, "SLTU", 0x00000000),
        (0x4, "XOR", 0x8000FFA0),
        (0x5, "SRL", 0x04000785),
        (0x6, "OR", 0x8000FFA5),
        (0x7, "AND", 0x00000005),
        (0x8, "SUB", 0x8000E1A0),
        (0x9, "RESERVED_0x9", 0x00000000),
        (0xA, "RESERVED_0xA", 0x00000000),
        (0xB, "RESERVED_0xB", 0x00000000),
        (0xC, "RESERVED_0xC", 0x00000000),
        (0xD, "SRA", 0xFC000785),
        (0xE, "RESERVED_0xE", 0x00000000),
        (0xF, "PASS_B", 0x00000F05),
    ]

    dut.op_a.value = primary_a
    dut.op_b.value = primary_b

    for alu_op, name, expected in primary_cases:
        dut.alu_op.value = alu_op
        await Timer(1, unit="ns")

        observed = int(dut.result.value)
        assert observed == expected, (
            f"{name} (alu_op=0x{alu_op:X}, op_a=0x{primary_a:08X}, op_b=0x{primary_b:08X}): "
            f"expected 0x{expected:08X}, got 0x{observed:08X}"
        )

    swapped_a = primary_b
    swapped_b = primary_a

    swapped_cases = [
        (0x2, "SLT", 0x00000000),
        (0x3, "SLTU", 0x00000001),
        (0x9, "RESERVED_0x9", 0x00000000),
        (0xA, "RESERVED_0xA", 0x00000000),
        (0xB, "RESERVED_0xB", 0x00000000),
        (0xC, "RESERVED_0xC", 0x00000000),
        (0xE, "RESERVED_0xE", 0x00000000),
    ]

    dut.op_a.value = swapped_a
    dut.op_b.value = swapped_b

    for alu_op, name, expected in swapped_cases:
        dut.alu_op.value = alu_op
        await Timer(1, unit="ns")

        observed = int(dut.result.value)
        assert observed == expected, (
            f"{name} swapped (alu_op=0x{alu_op:X}, op_a=0x{swapped_a:08X}, op_b=0x{swapped_b:08X}): "
            f"expected 0x{expected:08X}, got 0x{observed:08X}"
        )

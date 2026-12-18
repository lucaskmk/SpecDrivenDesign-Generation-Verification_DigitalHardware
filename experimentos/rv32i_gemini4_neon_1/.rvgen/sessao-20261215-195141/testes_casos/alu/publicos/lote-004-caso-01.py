import cocotb
from cocotb.triggers import Timer

MASK_32 = 0xFFFFFFFF
SHAMT_MASK = 0x1F

SHIFT_OPS = (
    ("SLL", 0x1),
    ("SRL", 0x5),
    ("SRA", 0xD),
)


def _expected_shift(op_name: str, op_a: int, op_b: int) -> int:
    """Compute the RV32I 32-bit shift result using only op_b[4:0]."""
    a = op_a & MASK_32
    shamt = op_b & SHAMT_MASK
    if op_name == "SLL":
        return (a << shamt) & MASK_32
    if op_name == "SRL":
        return a >> shamt
    if op_name == "SRA":
        if shamt == 0x0:
            return a
        signed_a = a - 0x100000000 if (a & 0x80000000) else a
        return (signed_a >> shamt) & MASK_32
    raise ValueError(f"Unsupported shift operation: {op_name}")


async def _apply_and_read(dut, op_a: int, op_b: int, alu_op: int) -> int:
    """Drive all ALU inputs and sample combinational result after settling."""
    dut.op_a.value = op_a & MASK_32
    dut.op_b.value = op_b & MASK_32
    dut.alu_op.value = alu_op & 0xF
    await Timer(1, unit="ns")
    return int(dut.result.value)


@cocotb.test()
async def test_alu_shift_amount_slicing_and_upper_bit_masking(dut):
    """Verify 5-bit shift-amount slicing and upper-bit masking for SLL, SRL, and SRA."""
    # Primary operand with bit 31 = 1, bit 0 = 1, and non-repeating nibbles so
    # zero shifts, single-bit weights, max shifts, and fill modes are distinct.
    op_a = 0x81234567

    # Zero, each single-bit weight in op_b[4:0], a multi-bit distance, and max (0x1F).
    shift_distances = (
        0x00000000,
        0x00000001,
        0x00000002,
        0x00000004,
        0x00000008,
        0x0000000D,
        0x00000010,
        0x0000001F,
    )

    # All-zero and representative non-zero patterns for ignored op_b[31:5],
    # including 0x00000400 from RV32I SRAI I-immediate encoding.
    upper_patterns = (
        0x00000000,
        0x00000020,
        0x00000400,
        0xFFFFFFE0,
    )

    # Part 1: Five-bit shift-distance boundary sweep for SLL, SRL, and SRA.
    for op_name, alu_op in SHIFT_OPS:
        for op_b in shift_distances:
            observed = await _apply_and_read(dut, op_a, op_b, alu_op)
            expected = _expected_shift(op_name, op_a, op_b)
            assert observed == expected, (
                f"{op_name} boundary shift mismatch "
                f"(alu_op=0x{alu_op:X}, op_a=0x{op_a:08X}, op_b=0x{op_b:08X}): "
                f"expected 0x{expected:08X}, got 0x{observed:08X}"
            )

    # Part 2: Invariance to upper 27 bits op_b[31:5] at zero and non-zero shamt.
    fixed_shamts = (0x00, 0x05)
    for op_name, alu_op in SHIFT_OPS:
        for shamt in fixed_shamts:
            baseline_op_b = shamt
            baseline_result = await _apply_and_read(dut, op_a, baseline_op_b, alu_op)
            expected = _expected_shift(op_name, op_a, baseline_op_b)
            assert baseline_result == expected, (
                f"{op_name} baseline shift mismatch "
                f"(alu_op=0x{alu_op:X}, op_a=0x{op_a:08X}, op_b=0x{baseline_op_b:08X}): "
                f"expected 0x{expected:08X}, got 0x{baseline_result:08X}"
            )

            for upper in upper_patterns[1:]:
                op_b = upper | shamt
                observed = await _apply_and_read(dut, op_a, op_b, alu_op)
                assert observed == expected and observed == baseline_result, (
                    f"{op_name} upper-bit masking mismatch "
                    f"(alu_op=0x{alu_op:X}, op_a=0x{op_a:08X}, op_b=0x{op_b:08X}, "
                    f"shamt=0x{shamt:02X}): expected 0x{expected:08X} "
                    f"(baseline 0x{baseline_result:08X}), got 0x{observed:08X}"
                )

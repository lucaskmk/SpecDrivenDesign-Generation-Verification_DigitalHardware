import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_int_alu_selector_decoding_defined_ops(dut):
    """With fixed operands, alu_op alone selects the function seen on result."""
    mask = 0xFFFFFFFF

    # Fixed pair: op_a is negative and op_b positive when read as signed, the
    # shift amount is 10, and op_a has one zero byte and bits 7, 10, 15 set.
    op_a = 0x9200C488
    op_b = 0x1234560A
    sh = op_b & 0x1F
    bit = 1 << sh

    def signed(value, width=32):
        """Interpret the low `width` bits of value as two's complement."""
        value &= (1 << width) - 1
        return value - (1 << width) if value >> (width - 1) else value

    a_bytes = op_a.to_bytes(4, "little")

    # Independent model of the normative Operations table. The list position
    # is not relied upon: each entry carries its own normative alu_op code.
    operations = [
        (0x00, "ADD", op_a + op_b),
        (0x01, "SUB", op_a - op_b),
        (0x02, "SLL", op_a << sh),
        (0x03, "SLT", int(signed(op_a) < signed(op_b))),
        (0x04, "SLTU", int(op_a < op_b)),
        (0x05, "XOR", op_a ^ op_b),
        (0x06, "SRL", op_a >> sh),
        (0x07, "SRA", signed(op_a) >> sh),
        (0x08, "OR", op_a | op_b),
        (0x09, "AND", op_a & op_b),
        (0x0A, "PASS_B", op_b),
        (0x0B, "SH1ADD", (op_a << 1) + op_b),
        (0x0C, "SH2ADD", (op_a << 2) + op_b),
        (0x0D, "SH3ADD", (op_a << 3) + op_b),
        (0x0E, "ANDN", op_a & ~op_b),
        (0x0F, "ORN", op_a | ~op_b),
        (0x10, "XNOR", ~(op_a ^ op_b)),
        (0x11, "MIN", min(signed(op_a), signed(op_b))),
        (0x12, "MINU", min(op_a, op_b)),
        (0x13, "MAX", max(signed(op_a), signed(op_b))),
        (0x14, "MAXU", max(op_a, op_b)),
        (0x15, "ZEXT_H", op_a & 0xFFFF),
        (0x16, "ROL", (op_a << sh) | (op_a >> (32 - sh))),
        (0x17, "ROR", (op_a >> sh) | (op_a << (32 - sh))),
        (0x18, "CLZ", 32 - op_a.bit_length()),
        (0x19, "CTZ", (op_a & -op_a).bit_length() - 1),
        (0x1A, "CPOP", bin(op_a).count("1")),
        (0x1B, "SEXT_B", signed(op_a, 8)),
        (0x1C, "SEXT_H", signed(op_a, 16)),
        (
            0x1D,
            "ORC_B",
            int.from_bytes(bytes(0xFF if b else 0x00 for b in a_bytes), "little"),
        ),
        (0x1E, "REV8", int.from_bytes(a_bytes, "big")),
        (0x1F, "BCLR", op_a & ~bit),
        (0x20, "BEXT", (op_a >> sh) & 1),
        (0x21, "BINV", op_a ^ bit),
        (0x22, "BSET", op_a | bit),
        (0x23, "CZERO_EQZ", 0 if op_b == 0 else op_a),
        (0x24, "CZERO_NEZ", 0 if op_b != 0 else op_a),
    ]
    operations = [(code, name, value & mask) for code, name, value in operations]

    # Stimulus sanity: the chosen pair must separate easily confused operations.
    expected_by_name = {name: value for _, name, value in operations}
    for first, second in (
        ("ADD", "SUB"),
        ("SRL", "SRA"),
        ("SLL", "SRL"),
        ("ROL", "ROR"),
        ("SLT", "SLTU"),
        ("MIN", "MINU"),
        ("MAX", "MAXU"),
        ("AND", "ANDN"),
        ("OR", "ORN"),
        ("XOR", "XNOR"),
        ("SH1ADD", "SH2ADD"),
        ("SH2ADD", "SH3ADD"),
        ("ZEXT_H", "SEXT_H"),
        ("SEXT_B", "SEXT_H"),
        ("CLZ", "CTZ"),
        ("BCLR", "BSET"),
        ("CZERO_EQZ", "CZERO_NEZ"),
    ):
        assert expected_by_name[first] != expected_by_name[second], (
            f"Stimulus op_a=0x{op_a:08X} op_b=0x{op_b:08X} does not separate "
            f"{first} from {second}: both expect 0x{expected_by_name[first]:08X}"
        )

    # Operands are driven once and stay constant for the whole sweep.
    dut.op_a.value = op_a
    dut.op_b.value = op_b

    mismatches = []
    for code, name, expected in operations:
        dut.alu_op.value = code
        await Timer(1, unit="ns")

        try:
            observed = int(dut.result.value)
            observed_text = f"0x{observed:08X}"
        except ValueError:
            # result contains values other than 0 and 1.
            observed = None
            observed_text = str(dut.result.value)

        if observed != expected:
            mismatches.append(
                f"{name} (alu_op=0x{code:02X}) op_a=0x{op_a:08X} "
                f"op_b=0x{op_b:08X}: expected 0x{expected:08X}, "
                f"observed {observed_text}"
            )

    assert not mismatches, (
        f"{len(mismatches)} of {len(operations)} defined operations mismatched:\n"
        + "\n".join(mismatches)
    )

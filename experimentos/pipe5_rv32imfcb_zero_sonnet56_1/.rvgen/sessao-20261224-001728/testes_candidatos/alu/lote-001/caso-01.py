import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def selector_decoding_non_add_codes(dut):
    """Each defined non-ADD selector code routes its own operation to result."""
    operand_a = 0x90F0C3A5
    operand_b = 0x3CA50F07

    # (code, name, expected result) from the normative selector table.
    selector_table = (
        (1, "SUB", 0x544BB49E),
        (2, "SLL", 0x7861D280),
        (3, "SLT", 0x00000001),
        (4, "SLTU", 0x00000000),
        (5, "XOR", 0xAC55CCA2),
        (6, "SRL", 0x0121E187),
        (7, "SRA", 0xFF21E187),
        (8, "OR", 0xBCF5CFA7),
        (9, "AND", 0x10A00305),
        (10, "PASSB", 0x3CA50F07),
        (11, "SH1ADD", 0x5E869651),
        (12, "SH2ADD", 0x80681D9B),
        (13, "SH3ADD", 0xC42B2C2F),
        (14, "ANDN", 0x8050C0A0),
        (15, "ORN", 0xD3FAF3FD),
        (16, "XNOR", 0x53AA335D),
        (17, "MIN", 0x90F0C3A5),
        (18, "MINU", 0x3CA50F07),
        (19, "MAX", 0x3CA50F07),
        (20, "MAXU", 0x90F0C3A5),
        (21, "ZEXTH", 0x0000C3A5),
        (22, "ROL", 0x7861D2C8),
        (23, "ROR", 0x4B21E187),
        (24, "CLZ", 0x00000000),
        (25, "CTZ", 0x00000000),
        (26, "CPOP", 0x0000000E),
        (27, "SEXTB", 0xFFFFFFA5),
        (28, "SEXTH", 0xFFFFC3A5),
        (29, "ORCB", 0xFFFFFFFF),
        (30, "REV8", 0xA5C3F090),
        (31, "BCLR", 0x90F0C325),
        (32, "BEXT", 0x00000001),
        (33, "BINV", 0x90F0C325),
        (34, "BSET", 0x90F0C3A5),
        (35, "CZEQZ", 0x90F0C3A5),
        (36, "CZNEZ", 0x00000000),
    )

    # Known values on every input before the first observation.
    dut.op.value = 0x00
    dut.a.value = operand_a
    dut.b.value = operand_b
    await Timer(1, unit="ns")

    failures = []
    for code, name, expected in selector_table:
        dut.op.value = code
        await Timer(1, unit="ns")

        value = dut.result.value
        if not value.is_resolvable:
            failures.append(
                f"code {code} ({name}): expected 0x{expected:08X}, "
                f"observed unresolved value {value}"
            )
            continue

        observed = int(value)
        if observed != expected:
            failures.append(
                f"code {code} ({name}): expected 0x{expected:08X}, "
                f"observed 0x{observed:08X}"
            )

    assert not failures, (
        f"Selector decoding failed with a=0x{operand_a:08X}, "
        f"b=0x{operand_b:08X}:\n" + "\n".join(failures)
    )

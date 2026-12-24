import cocotb
from cocotb.triggers import Timer


RESULT_SEL_ALU = 0x0
RESULT_SEL_MUL = 0x1

OPCODE_OP = 0x33
FUNCT7_ADD = 0x00
FUNCT7_MUL = 0x01
FUNCT3_ADD_MUL = 0x0


def encode_r_type(funct7, rs2, rs1, funct3, rd, opcode=OPCODE_OP):
    """Encode one 32-bit R-type instruction and return it as an integer word."""
    fields = (
        ("funct7", funct7, 0x7F),
        ("rs2", rs2, 0x1F),
        ("rs1", rs1, 0x1F),
        ("funct3", funct3, 0x7),
        ("rd", rd, 0x1F),
        ("opcode", opcode, 0x7F),
    )
    for name, value, maximum in fields:
        assert 0 <= value <= maximum, (
            f"R-type field {name}: expected a value in 0x0..0x{maximum:X}, "
            f"observed {value}"
        )
    word = (
        (funct7 << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (funct3 << 12)
        | (rd << 7)
        | opcode
    )
    return word & 0xFFFFFFFF


@cocotb.test()
async def mul_selects_multiplier_result_source(dut):
    """ADD must select the ALU result source and MUL the multiplier source."""
    add_source = "add x5, x6, x9"
    mul_source = "mul x5, x6, x9"
    add_word = encode_r_type(FUNCT7_ADD, rs2=9, rs1=6, funct3=FUNCT3_ADD_MUL, rd=5)
    mul_word = encode_r_type(FUNCT7_MUL, rs2=9, rs1=6, funct3=FUNCT3_ADD_MUL, rd=5)

    # Stimulus sanity: both words must match their canonical encodings.
    assert add_word == 0x009302B3, (
        f"stimulus '{add_source}': expected 0x009302B3, observed 0x{add_word:08X}"
    )
    assert mul_word == 0x029302B3, (
        f"stimulus '{mul_source}': expected 0x029302B3, observed 0x{mul_word:08X}"
    )

    # Stimulus sanity: only instr[25] separates ADD from MUL here.
    difference = add_word ^ mul_word
    assert difference == 0x02000000, (
        "stimulus: expected ADD/MUL encodings to differ by 0x02000000, "
        f"observed 0x{difference:08X} "
        f"(ADD=0x{add_word:08X}, MUL=0x{mul_word:08X})"
    )

    # These inputs stay constant, so only the instruction operation changes.
    dut.illegal_c.value = 0
    dut.frm.value = 0x2
    dut.fs.value = 0x1

    cases = (
        (add_source, add_word, RESULT_SEL_ALU),
        (mul_source, mul_word, RESULT_SEL_MUL),
    )

    for source, word, expected_sel in cases:
        dut.instr.value = word
        await Timer(1, unit="ns")

        context = (
            f"'{source}' instr=0x{word:08X} illegal_c=0 frm=0x2 fs=0x1"
        )

        # Support: the stimulus is accepted as a legal instruction.
        observed_illegal = dut.illegal.value
        assert observed_illegal == 0, (
            f"{context}: expected illegal=0, observed illegal={observed_illegal}"
        )

        # Focal: the operation determines the result source.
        observed_sel = dut.result_sel.value
        assert observed_sel == expected_sel, (
            f"{context}: expected result_sel=0x{expected_sel:X}, "
            f"observed result_sel={observed_sel}"
        )

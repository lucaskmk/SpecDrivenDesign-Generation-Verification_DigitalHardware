import re
import cocotb
from cocotb.triggers import Timer


_REG_ALIASES = {
    "zero": 0, "ra": 1, "sp": 2, "gp": 3, "tp": 4,
    "t0": 5, "t1": 6, "t2": 7,
    "s0": 8, "fp": 8, "s1": 9,
    "a0": 10, "a1": 11, "a2": 12, "a3": 13, "a4": 14, "a5": 15, "a6": 16, "a7": 17,
    "s2": 18, "s3": 19, "s4": 20, "s5": 21, "s6": 22, "s7": 23,
    "s8": 24, "s9": 25, "s10": 26, "s11": 27,
    "t3": 28, "t4": 29, "t5": 30, "t6": 31,
}

_LOAD_FUNCT3 = {
    "lb": 0x0,
    "lh": 0x1,
    "lw": 0x2,
    "lbu": 0x4,
    "lhu": 0x5,
}


def _parse_reg(token: str) -> int:
    name = token.strip().lower()
    if name in _REG_ALIASES:
        return _REG_ALIASES[name]
    if name.startswith("x") and name[1:].isdigit():
        idx = int(name[1:])
        if 0 <= idx <= 31:
            return idx
    raise ValueError(f"Invalid RV32I register: {token}")


def _parse_imm(token: str) -> int:
    return int(token.strip(), 0)


def assemble_rv32i(source: str) -> list[int]:
    """Assemble legal RV32I load source lines into 32-bit machine words."""
    instructions: list[int] = []
    for raw_line in source.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split(None, 1)
        mnemonic = parts[0].lower()
        if mnemonic not in _LOAD_FUNCT3 or len(parts) != 2:
            raise ValueError(f"Unsupported or malformed instruction: {raw_line}")
        match = re.fullmatch(r"\s*([^,]+)\s*,\s*([^(]+)\(([^)]+)\)\s*", parts[1])
        if not match:
            raise ValueError(f"Invalid load operand syntax: {raw_line}")
        rd = _parse_reg(match.group(1))
        imm = _parse_imm(match.group(2))
        rs1 = _parse_reg(match.group(3))
        if not (-0x800 <= imm <= 0x7FF):
            raise ValueError(f"12-bit signed immediate out of range: {imm}")
        funct3 = _LOAD_FUNCT3[mnemonic]
        opcode = 0x03
        word = ((imm & 0xFFF) << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode
        instructions.append(word)
    return instructions


@cocotb.test()
async def test_control_unit_load_width_and_extension_decoding(dut):
    """Verify combinational load funct3 decoding for data_width and load_unsigned."""
    program = "\n".join([
        "lb  x1, 0(x2)",
        "lh  x1, 0(x2)",
        "lw  x1, 0(x2)",
        "lbu x1, 0(x2)",
        "lhu x1, 0(x2)",
    ])
    words = assemble_rv32i(program)

    cases = [
        ("LB",  words[0], 0x0, 0x0, 0),
        ("LH",  words[1], 0x1, 0x1, 0),
        ("LW",  words[2], 0x2, 0x2, 0),
        ("LBU", words[3], 0x4, 0x0, 1),
        ("LHU", words[4], 0x5, 0x1, 1),
    ]

    observed_widths = {}
    observed_unsigned = {}

    for mnemonic, instr, exp_funct3, exp_data_width, exp_load_unsigned in cases:
        opcode = instr & 0x7F
        funct3 = (instr >> 12) & 0x7
        funct7 = (instr >> 25) & 0x7F

        assert opcode == 0x03, f"{mnemonic}: expected opcode 0x03, got 0x{opcode:02X}"
        assert funct3 == exp_funct3, f"{mnemonic}: expected funct3 0x{exp_funct3:X}, got 0x{funct3:X}"
        assert funct7 == 0x00, f"{mnemonic}: expected funct7 0x00, got 0x{funct7:02X}"

        dut.opcode.value = opcode
        dut.funct3.value = funct3
        dut.funct7.value = funct7
        await Timer(1, unit="ns")

        reg_write = int(dut.reg_write.value)
        alu_src_a = int(dut.alu_src_a.value)
        alu_src_b = int(dut.alu_src_b.value)
        alu_op = int(dut.alu_op.value)
        wb_sel = int(dut.wb_sel.value)
        is_branch = int(dut.is_branch.value)
        is_jal = int(dut.is_jal.value)
        is_jalr = int(dut.is_jalr.value)
        mem_write = int(dut.mem_write.value)
        data_width = int(dut.data_width.value)
        load_unsigned = int(dut.load_unsigned.value)

        assert reg_write == 1, f"{mnemonic}: expected reg_write 1, got {reg_write}"
        assert alu_src_a == 0, f"{mnemonic}: expected alu_src_a 0, got {alu_src_a}"
        assert alu_src_b == 0x1, f"{mnemonic}: expected alu_src_b 0x1, got 0x{alu_src_b:X}"
        assert alu_op == 0x0, f"{mnemonic}: expected alu_op 0x0, got 0x{alu_op:X}"
        assert wb_sel == 0x1, f"{mnemonic}: expected wb_sel 0x1, got 0x{wb_sel:X}"
        assert is_branch == 0, f"{mnemonic}: expected is_branch 0, got {is_branch}"
        assert is_jal == 0, f"{mnemonic}: expected is_jal 0, got {is_jal}"
        assert is_jalr == 0, f"{mnemonic}: expected is_jalr 0, got {is_jalr}"
        assert mem_write == 0, f"{mnemonic}: expected mem_write 0, got {mem_write}"
        assert data_width == exp_data_width, (
            f"{mnemonic}: expected data_width 0x{exp_data_width:X}, got 0x{data_width:X}"
        )
        assert load_unsigned == exp_load_unsigned, (
            f"{mnemonic}: expected load_unsigned {exp_load_unsigned}, got {load_unsigned}"
        )

        observed_widths[mnemonic] = data_width
        observed_unsigned[mnemonic] = load_unsigned

    assert len({observed_widths["LB"], observed_widths["LH"], observed_widths["LW"]}) == 3, (
        f"Expected distinct data_width values across LB, LH, LW, got {observed_widths}"
    )
    assert observed_widths["LBU"] == observed_widths["LB"], (
        f"Expected LBU data_width 0x{observed_widths['LBU']:X} to match LB 0x{observed_widths['LB']:X}"
    )
    assert observed_widths["LHU"] == observed_widths["LH"], (
        f"Expected LHU data_width 0x{observed_widths['LHU']:X} to match LH 0x{observed_widths['LH']:X}"
    )
    assert observed_unsigned["LB"] == 0 and observed_unsigned["LBU"] == 1, (
        f"Expected LB load_unsigned 0 and LBU load_unsigned 1, got {observed_unsigned}"
    )
    assert observed_unsigned["LH"] == 0 and observed_unsigned["LHU"] == 1, (
        f"Expected LH load_unsigned 0 and LHU load_unsigned 1, got {observed_unsigned}"
    )

import cocotb
from cocotb.triggers import Timer


_BRANCH_FUNCT3 = {
    "beq": 0x0,
    "bne": 0x1,
    "blt": 0x4,
    "bge": 0x5,
    "bltu": 0x6,
    "bgeu": 0x7,
}

_REG_ALIASES = {
    "zero": 0,
    "ra": 1,
    "sp": 2,
    "gp": 3,
    "tp": 4,
    "t0": 5,
    "t1": 6,
    "t2": 7,
    "s0": 8,
    "fp": 8,
    "s1": 9,
    "a0": 10,
    "a1": 11,
    "a2": 12,
    "a3": 13,
    "a4": 14,
    "a5": 15,
    "a6": 16,
    "a7": 17,
    "s2": 18,
    "s3": 19,
    "s4": 20,
    "s5": 21,
    "s6": 22,
    "s7": 23,
    "s8": 24,
    "s9": 25,
    "s10": 26,
    "s11": 27,
    "t3": 28,
    "t4": 29,
    "t5": 30,
    "t6": 31,
}


def _parse_reg(token: str) -> int:
    name = token.strip().lower()
    if name in _REG_ALIASES:
        return _REG_ALIASES[name]
    if name.startswith("x") and name[1:].isdigit():
        idx = int(name[1:])
        if 0 <= idx <= 31:
            return idx
    raise ValueError(f"Invalid RISC-V register: {token!r}")


def assemble_rv32i(source: str) -> list[int]:
    """Assemble RV32I conditional branch source with labels into 32-bit words."""
    labels: dict[str, int] = {}
    items: list[tuple[int, str, list[str]]] = []
    pc = 0

    for raw_line in source.splitlines():
        line = raw_line.split("#", 1)[0].split("//", 1)[0].strip()
        if not line:
            continue
        while ":" in line:
            label, rest = line.split(":", 1)
            label_name = label.strip()
            if not label_name:
                raise ValueError(f"Empty label in line: {raw_line!r}")
            if label_name in labels:
                raise ValueError(f"Duplicate label: {label_name!r}")
            labels[label_name] = pc
            line = rest.strip()
            if not line:
                break
        if not line:
            continue
        parts = line.replace(",", " ").split()
        mnemonic = parts[0].lower()
        operands = parts[1:]
        items.append((pc, mnemonic, operands))
        pc += 4

    words: list[int] = []
    for instr_pc, mnemonic, operands in items:
        if mnemonic not in _BRANCH_FUNCT3:
            raise ValueError(f"Unsupported mnemonic for branch assembler: {mnemonic!r}")
        if len(operands) != 3:
            raise ValueError(f"Expected 3 operands for {mnemonic}, got {operands!r}")

        rs1 = _parse_reg(operands[0])
        rs2 = _parse_reg(operands[1])
        target = operands[2]
        if target not in labels:
            raise ValueError(f"Undefined branch label: {target!r}")
        offset = labels[target] - instr_pc
        if offset % 2 != 0 or offset < -4096 or offset > 4094:
            raise ValueError(f"Branch offset out of range for {mnemonic}: {offset}")

        funct3 = _BRANCH_FUNCT3[mnemonic]
        word = (
            (((offset >> 12) & 0x1) << 31)
            | (((offset >> 5) & 0x3F) << 25)
            | ((rs2 & 0x1F) << 20)
            | ((rs1 & 0x1F) << 15)
            | ((funct3 & 0x7) << 12)
            | (((offset >> 1) & 0xF) << 8)
            | (((offset >> 11) & 0x1) << 7)
            | 0x63
        )
        words.append(word)

    return words


@cocotb.test()
async def test_branch_condition_decoding(dut):
    """Verify funct3 decoding across all six RV32I conditional branch instructions."""
    asm_program = """
        beq  x1, x2, branch_target
        bne  x1, x2, branch_target
        blt  x1, x2, branch_target
        bge  x1, x2, branch_target
        bltu x1, x2, branch_target
        bgeu x1, x2, branch_target
    branch_target:
    """
    instructions = assemble_rv32i(asm_program)

    cases = [
        ("BEQ", 0x1),
        ("BNE", 0x1),
        ("BLT", 0x3),
        ("BGE", 0x3),
        ("BLTU", 0x4),
        ("BGEU", 0x4),
    ]
    assert len(instructions) == len(cases), (
        f"Expected {len(cases)} assembled instructions, got {len(instructions)}"
    )

    observed_alu_ops: dict[str, int] = {}

    for word, (mnemonic, expected_alu_op) in zip(instructions, cases):
        opcode = word & 0x7F
        funct3 = (word >> 12) & 0x7
        funct7 = (word >> 25) & 0x7F

        assert opcode == 0x63, (
            f"{mnemonic}: expected branch opcode 0x63, got 0x{opcode:02X}"
        )
        assert funct7 == 0x00, (
            f"{mnemonic}: expected funct7 0x00, got 0x{funct7:02X}"
        )

        dut.opcode.value = opcode
        dut.funct3.value = funct3
        dut.funct7.value = funct7
        await Timer(1, unit="ns")

        expected = {
            "reg_write": 0,
            "alu_src_a": 0,
            "alu_src_b": 0x0,
            "alu_op": expected_alu_op,
            "wb_sel": 0x0,
            "is_branch": 1,
            "is_jal": 0,
            "is_jalr": 0,
            "mem_write": 0,
            "data_width": 0x0,
            "load_unsigned": 0,
        }

        observed = {
            "reg_write": int(dut.reg_write.value),
            "alu_src_a": int(dut.alu_src_a.value),
            "alu_src_b": int(dut.alu_src_b.value),
            "alu_op": int(dut.alu_op.value),
            "wb_sel": int(dut.wb_sel.value),
            "is_branch": int(dut.is_branch.value),
            "is_jal": int(dut.is_jal.value),
            "is_jalr": int(dut.is_jalr.value),
            "mem_write": int(dut.mem_write.value),
            "data_width": int(dut.data_width.value),
            "load_unsigned": int(dut.load_unsigned.value),
        }

        scalar_ports = {
            "reg_write",
            "alu_src_a",
            "is_branch",
            "is_jal",
            "is_jalr",
            "mem_write",
            "load_unsigned",
        }

        for port_name, exp_val in expected.items():
            obs_val = observed[port_name]
            if port_name in scalar_ports:
                assert obs_val == exp_val, (
                    f"{mnemonic} (funct3=0x{funct3:X}) {port_name}: "
                    f"expected {exp_val}, got {obs_val}"
                )
            else:
                assert obs_val == exp_val, (
                    f"{mnemonic} (funct3=0x{funct3:X}) {port_name}: "
                    f"expected 0x{exp_val:X}, got 0x{obs_val:X}"
                )

        observed_alu_ops[mnemonic] = observed["alu_op"]

    assert observed_alu_ops["BEQ"] == observed_alu_ops["BNE"] == 0x1, (
        f"Expected BEQ/BNE alu_op 0x1, got BEQ=0x{observed_alu_ops['BEQ']:X}, "
        f"BNE=0x{observed_alu_ops['BNE']:X}"
    )
    assert observed_alu_ops["BLT"] == observed_alu_ops["BGE"] == 0x3, (
        f"Expected BLT/BGE alu_op 0x3, got BLT=0x{observed_alu_ops['BLT']:X}, "
        f"BGE=0x{observed_alu_ops['BGE']:X}"
    )
    assert observed_alu_ops["BLTU"] == observed_alu_ops["BGEU"] == 0x4, (
        f"Expected BLTU/BGEU alu_op 0x4, got BLTU=0x{observed_alu_ops['BLTU']:X}, "
        f"BGEU=0x{observed_alu_ops['BGEU']:X}"
    )
    assert (
        len(
            {
                observed_alu_ops["BEQ"],
                observed_alu_ops["BLT"],
                observed_alu_ops["BLTU"],
            }
        )
        == 3
    ), (
        f"Expected distinct alu_op classes for equality, signed, and unsigned "
        f"branches, got BEQ=0x{observed_alu_ops['BEQ']:X}, "
        f"BLT=0x{observed_alu_ops['BLT']:X}, BLTU=0x{observed_alu_ops['BLTU']:X}"
    )

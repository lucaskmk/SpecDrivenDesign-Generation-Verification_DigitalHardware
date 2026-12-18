import re
import cocotb
from cocotb.triggers import Timer

_REG_MAP = {f"x{i}": i for i in range(32)}
_REG_MAP.update(
    {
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
)


def _parse_reg(token: str) -> int:
    key = token.strip().lower()
    if key not in _REG_MAP:
        raise ValueError(f"Unknown register: {token!r}")
    return _REG_MAP[key]


def _parse_imm(token: str) -> int:
    return int(token.strip(), 0)


def _parse_mem_operand(token: str) -> tuple[int, int]:
    match = re.fullmatch(r"\s*([^()]+)\s*\(\s*([^()]+)\s*\)\s*", token)
    if not match:
        raise ValueError(f"Invalid memory operand: {token!r}")
    return _parse_imm(match.group(1)), _parse_reg(match.group(2))


def assemble_rv32i(source: str) -> list[int]:
    """Assemble basic RV32I source with labels into 32-bit machine words."""
    labels: dict[str, int] = {}
    instructions: list[tuple[int, str, list[str]]] = []
    pc = 0

    for raw_line in source.splitlines():
        line = raw_line.split("#", 1)[0].split(";", 1)[0].strip()
        while ":" in line:
            label, rest = line.split(":", 1)
            label = label.strip()
            if not label:
                raise ValueError(f"Empty label in line: {raw_line!r}")
            labels[label] = pc
            line = rest.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        mnemonic = parts[0].lower()
        operands = [op.strip() for op in parts[1].split(",")] if len(parts) > 1 else []
        instructions.append((pc, mnemonic, operands))
        pc += 4

    words: list[int] = []
    for cur_pc, mnemonic, ops in instructions:
        if mnemonic == "lui":
            rd = _parse_reg(ops[0])
            imm = _parse_imm(ops[1])
            word = ((imm & 0xFFFFF) << 12) | (rd << 7) | 0x37
        elif mnemonic == "auipc":
            rd = _parse_reg(ops[0])
            imm = _parse_imm(ops[1])
            word = ((imm & 0xFFFFF) << 12) | (rd << 7) | 0x17
        elif mnemonic == "jal":
            rd = _parse_reg(ops[0])
            target = ops[1].strip()
            offset = labels[target] - cur_pc if target in labels else _parse_imm(target)
            imm21 = offset & 0x1FFFFF
            j20 = (imm21 >> 20) & 0x1
            j10_1 = (imm21 >> 1) & 0x3FF
            j11 = (imm21 >> 11) & 0x1
            j19_12 = (imm21 >> 12) & 0xFF
            word = (j20 << 31) | (j10_1 << 21) | (j11 << 20) | (j19_12 << 12) | (rd << 7) | 0x6F
        elif mnemonic == "jalr":
            rd = _parse_reg(ops[0])
            if len(ops) == 2:
                imm, rs1 = _parse_mem_operand(ops[1])
            else:
                rs1 = _parse_reg(ops[1])
                imm = _parse_imm(ops[2])
            word = ((imm & 0xFFF) << 20) | (rs1 << 15) | (0x0 << 12) | (rd << 7) | 0x67
        elif mnemonic == "beq":
            rs1 = _parse_reg(ops[0])
            rs2 = _parse_reg(ops[1])
            target = ops[2].strip()
            offset = labels[target] - cur_pc if target in labels else _parse_imm(target)
            imm13 = offset & 0x1FFF
            b12 = (imm13 >> 12) & 0x1
            b11 = (imm13 >> 11) & 0x1
            b10_5 = (imm13 >> 5) & 0x3F
            b4_1 = (imm13 >> 1) & 0xF
            word = (
                (b12 << 31)
                | (b10_5 << 25)
                | (rs2 << 20)
                | (rs1 << 15)
                | (0x0 << 12)
                | (b4_1 << 8)
                | (b11 << 7)
                | 0x63
            )
        elif mnemonic == "lb":
            rd = _parse_reg(ops[0])
            imm, rs1 = _parse_mem_operand(ops[1])
            word = ((imm & 0xFFF) << 20) | (rs1 << 15) | (0x0 << 12) | (rd << 7) | 0x03
        elif mnemonic == "sb":
            rs2 = _parse_reg(ops[0])
            imm, rs1 = _parse_mem_operand(ops[1])
            imm12 = imm & 0xFFF
            imm_hi = (imm12 >> 5) & 0x7F
            imm_lo = imm12 & 0x1F
            word = (imm_hi << 25) | (rs2 << 20) | (rs1 << 15) | (0x0 << 12) | (imm_lo << 7) | 0x23
        elif mnemonic == "addi":
            rd = _parse_reg(ops[0])
            rs1 = _parse_reg(ops[1])
            imm = _parse_imm(ops[2])
            word = ((imm & 0xFFF) << 20) | (rs1 << 15) | (0x0 << 12) | (rd << 7) | 0x13
        elif mnemonic == "add":
            rd = _parse_reg(ops[0])
            rs1 = _parse_reg(ops[1])
            rs2 = _parse_reg(ops[2])
            word = (0x00 << 25) | (rs2 << 20) | (rs1 << 15) | (0x0 << 12) | (rd << 7) | 0x33
        else:
            raise ValueError(f"Unsupported mnemonic: {mnemonic!r}")

        words.append(word & 0xFFFFFFFF)

    return words


@cocotb.test()
async def test_control_unit_major_opcode_discrimination(dut):
    """Verify combinational decoding across all nine RV32I major opcodes with baseline zero funct3/funct7."""
    dut.opcode.value = 0x00
    dut.funct3.value = 0x0
    dut.funct7.value = 0x00
    await Timer(1, unit="ns")

    # Each representative instruction keeps funct3 = 0x0 and funct7 = 0x00.
    cases = [
        (
            "LUI",
            "lui x1, 0",
            {
                "reg_write": 1,
                "alu_src_a": 0,
                "alu_src_b": 0x3,
                "alu_op": 0xA,
                "wb_sel": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
                "mem_write": 0,
                "data_width": 0x0,
                "load_unsigned": 0,
            },
        ),
        (
            "AUIPC",
            "auipc x1, 0",
            {
                "reg_write": 1,
                "alu_src_a": 1,
                "alu_src_b": 0x3,
                "alu_op": 0x0,
                "wb_sel": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
                "mem_write": 0,
                "data_width": 0x0,
                "load_unsigned": 0,
            },
        ),
        (
            "JAL",
            "target:\n    jal x1, target",
            {
                "reg_write": 1,
                "alu_src_a": 0,
                "alu_src_b": 0x0,
                "alu_op": 0x0,
                "wb_sel": 0x2,
                "is_branch": 0,
                "is_jal": 1,
                "is_jalr": 0,
                "mem_write": 0,
                "data_width": 0x0,
                "load_unsigned": 0,
            },
        ),
        (
            "JALR",
            "jalr x1, 0(x2)",
            {
                "reg_write": 1,
                "alu_src_a": 0,
                "alu_src_b": 0x1,
                "alu_op": 0x0,
                "wb_sel": 0x2,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 1,
                "mem_write": 0,
                "data_width": 0x0,
                "load_unsigned": 0,
            },
        ),
        (
            "BEQ",
            "target:\n    beq x1, x2, target",
            {
                "reg_write": 0,
                "alu_src_a": 0,
                "alu_src_b": 0x0,
                "alu_op": 0x1,
                "wb_sel": 0x0,
                "is_branch": 1,
                "is_jal": 0,
                "is_jalr": 0,
                "mem_write": 0,
                "data_width": 0x0,
                "load_unsigned": 0,
            },
        ),
        (
            "LB",
            "lb x1, 0(x2)",
            {
                "reg_write": 1,
                "alu_src_a": 0,
                "alu_src_b": 0x1,
                "alu_op": 0x0,
                "wb_sel": 0x1,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
                "mem_write": 0,
                "data_width": 0x0,
                "load_unsigned": 0,
            },
        ),
        (
            "SB",
            "sb x2, 0(x1)",
            {
                "reg_write": 0,
                "alu_src_a": 0,
                "alu_src_b": 0x2,
                "alu_op": 0x0,
                "wb_sel": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
                "mem_write": 1,
                "data_width": 0x0,
                "load_unsigned": 0,
            },
        ),
        (
            "ADDI",
            "addi x1, x2, 0",
            {
                "reg_write": 1,
                "alu_src_a": 0,
                "alu_src_b": 0x1,
                "alu_op": 0x0,
                "wb_sel": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
                "mem_write": 0,
                "data_width": 0x0,
                "load_unsigned": 0,
            },
        ),
        (
            "ADD",
            "add x1, x2, x3",
            {
                "reg_write": 1,
                "alu_src_a": 0,
                "alu_src_b": 0x0,
                "alu_op": 0x0,
                "wb_sel": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
                "mem_write": 0,
                "data_width": 0x0,
                "load_unsigned": 0,
            },
        ),
    ]

    vector_ports = {"alu_src_b", "alu_op", "wb_sel", "data_width"}
    port_order = [
        "reg_write",
        "alu_src_a",
        "alu_src_b",
        "alu_op",
        "wb_sel",
        "is_branch",
        "is_jal",
        "is_jalr",
        "mem_write",
        "data_width",
        "load_unsigned",
    ]

    observed_by_class: dict[str, tuple[int, ...]] = {}

    for name, asm_src, expected in cases:
        instr = assemble_rv32i(asm_src)[0]
        opcode = instr & 0x7F
        funct3 = (instr >> 12) & 0x7
        funct7 = (instr >> 25) & 0x7F

        assert funct3 == 0x0, f"{name}: expected baseline funct3 0x0, got 0x{funct3:X}"
        assert funct7 == 0x00, f"{name}: expected baseline funct7 0x00, got 0x{funct7:X}"

        dut.opcode.value = opcode
        dut.funct3.value = funct3
        dut.funct7.value = funct7
        await Timer(1, unit="ns")

        observed = {port: int(getattr(dut, port).value) for port in port_order}
        for port in port_order:
            exp_val = expected[port]
            obs_val = observed[port]
            if port in vector_ports:
                assert obs_val == exp_val, (
                    f"{name} (opcode 0x{opcode:02X}): expected {port} 0x{exp_val:X}, "
                    f"got 0x{obs_val:X}"
                )
            else:
                assert obs_val == exp_val, (
                    f"{name} (opcode 0x{opcode:02X}): expected {port} {exp_val}, got {obs_val}"
                )

        observed_by_class[name] = tuple(observed[port] for port in port_order)

    assert len(set(observed_by_class.values())) == len(cases), (
        f"Expected {len(cases)} distinct control tuples across major opcodes, "
        f"got {len(set(observed_by_class.values()))}: {observed_by_class}"
    )
    assert observed_by_class["LUI"] != observed_by_class["AUIPC"], (
        f"Expected LUI and AUIPC control tuples to differ, both were {observed_by_class['LUI']}"
    )
    assert observed_by_class["JAL"] != observed_by_class["JALR"], (
        f"Expected JAL and JALR control tuples to differ, both were {observed_by_class['JAL']}"
    )
    assert observed_by_class["ADDI"] != observed_by_class["ADD"], (
        f"Expected ADDI and ADD control tuples to differ, both were {observed_by_class['ADDI']}"
    )
    assert observed_by_class["LB"] != observed_by_class["SB"], (
        f"Expected LB and SB control tuples to differ, both were {observed_by_class['LB']}"
    )

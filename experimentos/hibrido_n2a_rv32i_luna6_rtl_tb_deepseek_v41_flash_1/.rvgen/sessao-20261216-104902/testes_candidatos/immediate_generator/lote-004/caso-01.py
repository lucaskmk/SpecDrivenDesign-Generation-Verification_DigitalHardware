"""Cocotb test for the ``immediate_generator`` component.

Focal behavior
--------------
The least-significant S-immediate source bit (``instr(7)``) contributes to
``imm_s`` bit zero.

The stimulus is a legal ``SB`` store with a positive one-byte offset and a
zero base register, so the S-immediate has only its least-significant payload
bit set.  The instruction is produced by a small local RV32I assembler; no
nonzero instruction is hand-encoded.
"""

import re

import cocotb
from cocotb.triggers import Timer


# ---------------------------------------------------------------------------
# Minimal RV32I assembler (only the forms this test needs, plus neighbours).
# ---------------------------------------------------------------------------

_REGS = {f"x{i}": i for i in range(32)}
_REGS.update({
    "zero": 0, "ra": 1, "sp": 2, "gp": 3, "tp": 4,
    "t0": 5, "t1": 6, "t2": 7,
    "s0": 8, "fp": 8, "s1": 9,
    "a0": 10, "a1": 11,
    "a2": 12, "a3": 13, "a4": 14, "a5": 15, "a6": 16, "a7": 17,
    "s2": 18, "s3": 19, "s4": 20, "s5": 21, "s6": 22, "s7": 23,
    "s8": 24, "s9": 25, "s10": 26, "s11": 27,
    "t3": 28, "t4": 29, "t5": 30, "t6": 31,
})


def _reg(name):
    name = name.strip()
    if name not in _REGS:
        raise ValueError(f"unknown register: {name!r}")
    return _REGS[name]


def _imm(token, addr, labels):
    token = token.strip()
    if token in labels:
        return labels[token] - addr
    return int(token, 0)


def _r(funct7, rs2, rs1, funct3, rd, opcode=0x33):
    return (((funct7 & 0x7F) << 25) | ((rs2 & 0x1F) << 20)
            | ((rs1 & 0x1F) << 15) | ((funct3 & 0x7) << 12)
            | ((rd & 0x1F) << 7) | (opcode & 0x7F))


def _i(imm, rs1, funct3, rd, opcode):
    return (((imm & 0xFFF) << 20) | ((rs1 & 0x1F) << 15)
            | ((funct3 & 0x7) << 12) | ((rd & 0x1F) << 7)
            | (opcode & 0x7F))


def _s(imm, rs2, rs1, funct3, opcode):
    imm &= 0xFFF
    return ((((imm >> 5) & 0x7F) << 25) | ((rs2 & 0x1F) << 20)
            | ((rs1 & 0x1F) << 15) | ((funct3 & 0x7) << 12)
            | ((imm & 0x1F) << 7) | (opcode & 0x7F))


def _b(imm, rs2, rs1, funct3, opcode=0x63):
    imm &= 0x1FFF
    return ((((imm >> 12) & 0x1) << 31) | (((imm >> 5) & 0x3F) << 25)
            | ((rs2 & 0x1F) << 20) | ((rs1 & 0x1F) << 15)
            | ((funct3 & 0x7) << 12) | (((imm >> 1) & 0xF) << 8)
            | (((imm >> 11) & 0x1) << 7) | (opcode & 0x7F))


def _u(imm, rd, opcode):
    return (((imm & 0xFFFFF) << 12) | ((rd & 0x1F) << 7) | (opcode & 0x7F))


def _j(imm, rd, opcode=0x6F):
    imm &= 0x1FFFFF
    return ((((imm >> 20) & 0x1) << 31) | (((imm >> 1) & 0x3FF) << 21)
            | (((imm >> 11) & 0x1) << 20) | (((imm >> 12) & 0xFF) << 12)
            | ((rd & 0x1F) << 7) | (opcode & 0x7F))


def _encode(line, addr, labels):
    parts = line.replace(",", " ").replace("(", " ").replace(")", " ").split()
    op = parts[0].lower()
    a = parts[1:]

    if op == "nop":
        return 0x00000013

    if op in ("add", "sub", "sll", "slt", "sltu", "xor", "srl", "sra", "or", "and"):
        funct3 = {"add": 0, "sub": 0, "sll": 1, "slt": 2, "sltu": 3,
                  "xor": 4, "srl": 5, "sra": 5, "or": 6, "and": 7}[op]
        funct7 = 0x20 if op in ("sub", "sra") else 0x00
        return _r(funct7, _reg(a[2]), _reg(a[1]), funct3, _reg(a[0]))

    if op in ("addi", "slti", "sltiu", "xori", "ori", "andi"):
        funct3 = {"addi": 0, "slti": 2, "sltiu": 3,
                  "xori": 4, "ori": 6, "andi": 7}[op]
        return _i(_imm(a[2], addr, labels), _reg(a[1]), funct3, _reg(a[0]), 0x13)

    if op in ("slli", "srli", "srai"):
        funct3 = {"slli": 1, "srli": 5, "srai": 5}[op]
        funct7 = 0x20 if op == "srai" else 0x00
        shamt = _imm(a[2], addr, labels) & 0x1F
        return _i((funct7 << 5) | shamt, _reg(a[1]), funct3, _reg(a[0]), 0x13)

    if op in ("lb", "lh", "lw", "lbu", "lhu"):
        funct3 = {"lb": 0, "lh": 1, "lw": 2, "lbu": 4, "lhu": 5}[op]
        return _i(_imm(a[1], addr, labels), _reg(a[2]), funct3, _reg(a[0]), 0x03)

    if op in ("sb", "sh", "sw"):
        funct3 = {"sb": 0, "sh": 1, "sw": 2}[op]
        return _s(_imm(a[1], addr, labels), _reg(a[0]), _reg(a[2]), funct3, 0x23)

    if op in ("beq", "bne", "blt", "bge", "bltu", "bgeu"):
        funct3 = {"beq": 0, "bne": 1, "blt": 4,
                  "bge": 5, "bltu": 6, "bgeu": 7}[op]
        return _b(_imm(a[2], addr, labels), _reg(a[1]), _reg(a[0]), funct3)

    if op in ("lui", "auipc"):
        opcode = 0x37 if op == "lui" else 0x17
        return _u(_imm(a[1], addr, labels), _reg(a[0]), opcode)

    if op == "jal":
        return _j(_imm(a[1], addr, labels), _reg(a[0]))

    if op == "jalr":
        return _i(_imm(a[1], addr, labels), _reg(a[2]), 0, _reg(a[0]), 0x67)

    raise ValueError(f"unsupported instruction: {line!r}")


def assemble_rv32i(source):
    """Assemble a small RV32I program into a list of 32-bit words."""
    lines = []
    for raw in source.splitlines():
        line = raw.split("#")[0].strip()
        if line:
            lines.append(line)

    labels = {}
    parsed = []
    pc = 0
    for line in lines:
        while True:
            m = re.match(r"^([A-Za-z_.$][\w.$]*):\s*(.*)$", line)
            if not m:
                break
            labels[m.group(1)] = pc
            line = m.group(2).strip()
            if not line:
                break
        if not line:
            continue
        parsed.append((pc, line))
        pc += 4

    return [_encode(line, addr, labels) for addr, line in parsed]


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_imm_s_low_bit_routing(dut):
    """The S-immediate's least-significant source bit drives ``imm_s(0)``."""

    # --- Prerequisite: zero-input baseline -------------------------------
    dut.instr.value = 0x00000000
    await Timer(1, unit="ns")
    for name in ("imm_i", "imm_s", "imm_b", "imm_u", "imm_j"):
        got = int(getattr(dut, name).value)
        assert got == 0x00000000, (
            f"{name} expected 0x00000000 for instr = 0x00000000, "
            f"got 0x{got:08X}"
        )

    # --- New factor: S-immediate low-bit routing -------------------------
    # Legal SB store with a positive one-byte offset and zero base register:
    # only the least-significant S-immediate payload bit is set.
    program = assemble_rv32i("sb x0, 1(x0)")
    assert len(program) == 1, (
        f"expected a single assembled instruction, got {len(program)}"
    )
    instr = program[0]

    # Sanity: the assembled word is a legal SB (opcode 0x23, funct3 0x0).
    assert (instr & 0x7F) == 0x23, (
        f"assembled word 0x{instr:08X} is not a store (opcode != 0x23)"
    )
    assert ((instr >> 12) & 0x7) == 0x0, (
        f"assembled word 0x{instr:08X} is not an SB (funct3 != 0x0)"
    )

    dut.instr.value = instr
    await Timer(1, unit="ns")

    got = int(dut.imm_s.value)
    assert got == 0x00000001, (
        f"imm_s expected 0x00000001 for instr = 0x{instr:08X} "
        f"(sb x0, 1(x0)), got 0x{got:08X}"
    )

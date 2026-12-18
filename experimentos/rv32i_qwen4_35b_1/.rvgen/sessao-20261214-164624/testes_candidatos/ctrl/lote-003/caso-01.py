"""Standalone Cocotb test for the combinational main decoder entity ``ctrl``.

Focal behaviour (one new case, no support sequence):

    A store-class RV32I instruction requests a memory-write transaction
    (``mem_write`` at logic 1) while the register commit stays inactive
    (``reg_write`` at logic 0), with the read side of the memory interface
    idle and the write-back select idle.

The single stimulus word is produced from legal assembly source by the local
``assemble_rv32i`` helper defined below; the instruction is never hand-encoded.
``ctrl`` is purely combinational (no ``clk``, no ``rst`` port), so the test
drives only ``instr`` and samples the nine outputs after a short settling
delay.  There is exactly one vector, one sample point, and no state.
"""

import re

import cocotb
from cocotb.triggers import Timer

# ---------------------------------------------------------------------------
# Local helper: a minimal RV32I assembler used to build legal stimulus words.
# ---------------------------------------------------------------------------

_REGISTER_ALIASES = {
    "zero": 0, "ra": 1, "sp": 2, "gp": 3, "tp": 4,
    "t0": 5, "t1": 6, "t2": 7,
    "s0": 8, "fp": 8, "s1": 9,
    "a0": 10, "a1": 11, "a2": 12, "a3": 13,
    "a4": 14, "a5": 15, "a6": 16, "a7": 17,
}

# mnemonic -> (funct3, funct7) for the register-register class, opcode 0110011
_R_TYPE = {
    "add": (0x0, 0x00), "sub": (0x0, 0x20),
    "sll": (0x1, 0x00), "slt": (0x2, 0x00), "sltu": (0x3, 0x00),
    "xor": (0x4, 0x00), "srl": (0x5, 0x00), "sra": (0x5, 0x20),
    "or": (0x6, 0x00), "and": (0x7, 0x00),
}

# mnemonic -> funct3 for the immediate class, opcode 0010011
_IMMEDIATE_F3 = {
    "addi": 0x0, "slti": 0x2, "sltiu": 0x3,
    "xori": 0x4, "ori": 0x6, "andi": 0x7,
    "slli": 0x1, "srli": 0x5, "srai": 0x5,
}

# funct7 bits carried in imm[11:5] of the shifted immediate forms
_SHIFT_FUNCT7 = {"slli": 0x00, "srli": 0x00, "srai": 0x20}

_LOAD_F3 = {"lb": 0x0, "lh": 0x1, "lw": 0x2, "lbu": 0x4, "lhu": 0x5}
_STORE_F3 = {"sb": 0x0, "sh": 0x1, "sw": 0x2}
_BRANCH_F3 = {"beq": 0x0, "bne": 0x1, "blt": 0x4, "bltu": 0x5, "bge": 0x6, "bgeu": 0x7}

_OP = 0x33
_OP_IMM = 0x13
_LOAD = 0x03
_STORE = 0x23
_BRANCH = 0x63
_JAL = 0x6F
_JALR = 0x67
_LUI = 0x37
_AUIPC = 0x17

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_MNEMONIC_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*(.*)$", re.DOTALL)
_MEMORY_RE = re.compile(r"^\s*(.*?)\s*\(\s*([^()]+?)\s*\)\s*$")
_NUMBER_RE = re.compile(r"^[-+]?(?:0[xX][0-9a-fA-F]+|[0-9]+)$")


def _reg(token):
    """Return the register index of a register operand such as ``x17``."""
    text = token.strip().lower()
    if text in _REGISTER_ALIASES:
        return _REGISTER_ALIASES[text]
    if text.startswith("x") and text[1:].isdigit():
        number = int(text[1:])
        if 0 <= number <= 31:
            return number
    raise ValueError("unsupported register operand: {0!r}".format(token))


def _number(token):
    """Return the numeric value of a decimal or hexadecimal token."""
    text = token.strip().replace("_", "")
    negative = text.startswith("-")
    body = text[1:] if text[:1] in ("-", "+") else text
    if body[:2].lower() == "0x":
        value = int(body, 16)
    else:
        value = int(body, 10)
    return -value if negative else value


def _offset(token):
    """Return an immediate as an int, or a label name as a str."""
    text = token.strip()
    if _NUMBER_RE.match(text):
        return _number(text)
    if _IDENTIFIER_RE.match(text):
        return text
    raise ValueError("unsupported immediate or label: {0!r}".format(token))


def _memory_operands(operand):
    """Split ``offset(base)`` into its offset token and its base-register token."""
    match = _MEMORY_RE.match(operand)
    if match is None:
        raise ValueError("expected offset(register) operand, got {0!r}".format(operand))
    return match.group(1).strip(), match.group(2).strip()


def _split_operands(text):
    if not text:
        return []
    return [item.strip() for item in text.split(",")]


def _parse(text):
    """Parse one assembly line into a dictionary describing the encoding."""
    match = _MNEMONIC_RE.match(text)
    if match is None:
        raise ValueError("cannot parse instruction line: {0!r}".format(text))
    mnemonic = match.group(1).lower()
    operands = _split_operands(match.group(2))

    if mnemonic in _STORE_F3:
        if len(operands) != 2:
            raise ValueError("store expects rs2, offset(rs1): {0!r}".format(text))
        offset, base = _memory_operands(operands[1])
        return {"kind": "s", "opcode": _STORE, "funct3": _STORE_F3[mnemonic],
                "rs1": _reg(base), "rs2": _reg(operands[0]), "imm": _offset(offset)}

    if mnemonic in _LOAD_F3:
        if len(operands) != 2:
            raise ValueError("load expects rd, offset(rs1): {0!r}".format(text))
        offset, base = _memory_operands(operands[1])
        return {"kind": "i", "opcode": _LOAD, "funct3": _LOAD_F3[mnemonic],
                "rd": _reg(operands[0]), "rs1": _reg(base), "imm": _offset(offset)}

    if mnemonic in _BRANCH_F3:
        if len(operands) != 3:
            raise ValueError("branch expects rs1, rs2, target: {0!r}".format(text))
        return {"kind": "b", "opcode": _BRANCH, "funct3": _BRANCH_F3[mnemonic],
                "rs1": _reg(operands[0]), "rs2": _reg(operands[1]),
                "imm": _offset(operands[2])}

    if mnemonic == "jal":
        if len(operands) == 1:
            return {"kind": "j", "opcode": _JAL, "rd": 0, "imm": _offset(operands[0])}
        if len(operands) == 2:
            return {"kind": "j", "opcode": _JAL, "rd": _reg(operands[0]),
                    "imm": _offset(operands[1])}
        raise ValueError("jal expects [rd,] target: {0!r}".format(text))

    if mnemonic == "jalr":
        if len(operands) == 3:
            return {"kind": "i", "opcode": _JALR, "funct3": 0x0,
                    "rd": _reg(operands[0]), "rs1": _reg(operands[1]),
                    "imm": _offset(operands[2])}
        if len(operands) == 2:
            if _MEMORY_RE.match(operands[1]) is not None:
                offset, base = _memory_operands(operands[1])
                return {"kind": "i", "opcode": _JALR, "funct3": 0x0,
                        "rd": _reg(operands[0]), "rs1": _reg(base),
                        "imm": _offset(offset)}
            return {"kind": "i", "opcode": _JALR, "funct3": 0x0,
                    "rd": _reg(operands[0]), "rs1": _reg(operands[1]), "imm": 0}
        raise ValueError("jalr expects rd, rs1, imm: {0!r}".format(text))

    if mnemonic in ("lui", "auipc"):
        if len(operands) != 2:
            raise ValueError("upper immediate expects rd, imm: {0!r}".format(text))
        opcode = _LUI if mnemonic == "lui" else _AUIPC
        return {"kind": "u", "opcode": opcode, "rd": _reg(operands[0]),
                "imm": _number(operands[1])}

    if mnemonic in _R_TYPE:
        if len(operands) != 3:
            raise ValueError("register operation expects rd, rs1, rs2: {0!r}".format(text))
        funct3, funct7 = _R_TYPE[mnemonic]
        return {"kind": "r", "opcode": _OP, "funct3": funct3, "funct7": funct7,
                "rd": _reg(operands[0]), "rs1": _reg(operands[1]),
                "rs2": _reg(operands[2])}

    if mnemonic in _IMMEDIATE_F3:
        if len(operands) != 3:
            raise ValueError("immediate operation expects rd, rs1, imm: {0!r}".format(text))
        funct3 = _IMMEDIATE_F3[mnemonic]
        value = _number(operands[2])
        if mnemonic in _SHIFT_FUNCT7:
            # For the shifted immediate forms, imm[11:5] carries funct7 and
            # imm[4:0] carries the shift amount.
            imm = ((_SHIFT_FUNCT7[mnemonic] & 0x7F) << 5) | (value & 0x1F)
        else:
            imm = value
        return {"kind": "i", "opcode": _OP_IMM, "funct3": funct3,
                "rd": _reg(operands[0]), "rs1": _reg(operands[1]), "imm": imm}

    raise ValueError("unsupported mnemonic: {0!r}".format(mnemonic))


def _emit(item):
    """Encode a parsed instruction dictionary into one 32-bit word."""
    imm = item.get("imm", 0)
    opcode = item["opcode"]
    kind = item["kind"]

    if kind == "u":
        word = (imm & 0xFFFFF) << 12
        word |= (item["rd"] & 0x1F) << 7

    elif kind == "j":
        if imm & 0x1:
            raise ValueError("jump target must be a multiple of 2: {0}".format(imm))
        if not (-1048576 <= imm <= 1048574):
            raise ValueError("jump target out of range: {0}".format(imm))
        word = ((imm >> 20) & 0x1) << 31
        word |= ((imm >> 1) & 0x3FF) << 21
        word |= ((imm >> 11) & 0x1) << 20
        word |= ((imm >> 12) & 0xFF) << 12
        word |= (item["rd"] & 0x1F) << 7

    elif kind == "b":
        if imm & 0x1:
            raise ValueError("branch target must be a multiple of 2: {0}".format(imm))
        if not (-4096 <= imm <= 4094):
            raise ValueError("branch target out of range: {0}".format(imm))
        word = ((imm >> 12) & 0x1) << 31
        word |= ((imm >> 5) & 0x3F) << 25
        word |= ((imm >> 1) & 0xF) << 8
        word |= ((imm >> 11) & 0x1) << 7
        word |= (item["rs2"] & 0x1F) << 20
        word |= (item["rs1"] & 0x1F) << 15
        word |= (item["funct3"] & 0x7) << 12

    elif kind == "s":
        if not (-2048 <= imm <= 2047):
            raise ValueError("store offset out of range: {0}".format(imm))
        word = ((imm >> 5) & 0x7F) << 25
        word |= (imm & 0x1F) << 7
        word |= (item["rs2"] & 0x1F) << 20
        word |= (item["rs1"] & 0x1F) << 15
        word |= (item["funct3"] & 0x7) << 12

    elif kind == "i":
        if not (-2048 <= imm <= 2047):
            raise ValueError("immediate out of range: {0}".format(imm))
        word = (imm & 0xFFF) << 20
        word |= (item["rs1"] & 0x1F) << 15
        word |= (item["funct3"] & 0x7) << 12
        word |= (item["rd"] & 0x1F) << 7

    elif kind == "r":
        word = ((item["funct7"] & 0x7F) << 25)
        word |= (item["rs2"] & 0x1F) << 20
        word |= (item["rs1"] & 0x1F) << 15
        word |= (item["funct3"] & 0x7) << 12
        word |= (item["rd"] & 0x1F) << 7

    else:
        raise ValueError("unknown instruction kind: {0!r}".format(kind))

    return (word | opcode) & 0xFFFFFFFF


def assemble_rv32i(source):
    """Assemble RV32I source text and return one 32-bit word per instruction.

    Blank lines and ``#`` comments are ignored.  A line may define a label as
    ``name:`` optionally followed by the instruction of that same address.
    Branch and jump targets may be labels; they are encoded as PC-relative
    offsets from the instruction that uses them.
    """
    labels = {}
    instructions = []
    word_index = 0

    for raw_line in source.splitlines():
        text = raw_line.split("#", 1)[0].strip()
        if not text:
            continue
        if ":" in text:
            head, _, rest = text.partition(":")
            head = head.strip()
            if not _IDENTIFIER_RE.match(head):
                raise ValueError("invalid label: {0!r}".format(head))
            labels[head] = word_index
            text = rest.strip()
            if not text:
                continue
        instructions.append((word_index, text))
        word_index += 1

    words = []
    for index, text in instructions:
        item = _parse(text)
        target = item.get("imm", 0)
        if isinstance(target, str):
            if target not in labels:
                raise NameError("undefined label: {0!r}".format(target))
            item["imm"] = 4 * labels[target] - 4 * index
        words.append(_emit(item))
    return words


# ---------------------------------------------------------------------------
# Reporting helpers
# ---------------------------------------------------------------------------

_VECTOR_OUTPUTS = ("alu_op", "mem_width")


def _hex32(value):
    return "0x{0:08X}".format(value & 0xFFFFFFFF)


def _format(name, value):
    if name in _VECTOR_OUTPUTS:
        return "0x{0:X}".format(value)
    return str(int(value))


# ---------------------------------------------------------------------------
# The single test
# ---------------------------------------------------------------------------

@cocotb.test()
async def test_store_word_requests_memory_write_without_register_commit(dut):
    """One store-class word: ``mem_write`` = 1 while ``reg_write`` = 0.

    ``ctrl`` is purely combinational and has no clock and no reset port, so
    the test drives the single input ``instr`` with one legal word-store
    instruction and samples the nine outputs after a short settling delay.
    The stimulus comes from legal assembly source via ``assemble_rv32i`` and
    uses distinct non-zero ``rd``/``rs1``/``rs2`` indices and a non-zero
    immediate offset, so no output can be explained by a zero register field.
    """
    source = "sw x19, 0x020(x17)"

    words = assemble_rv32i(source)
    assert len(words) == 1, (
        "the stimulus must be a single word: expected 1 assembled word from "
        "{0!r}, observed {1}".format(source, len(words))
    )
    word = words[0]

    # Drive every input of the DUT to a known value before sampling anything.
    dut.instr.value = word

    # No clock exists on this entity, so the outputs settle within the same
    # simulation time step; wait a short delay before reading them.
    await Timer(1, unit="ns")

    observed = {
        "reg_write": int(dut.reg_write.value),
        "alu_src": int(dut.alu_src.value),
        "alu_op": int(dut.alu_op.value),
        "mem_read": int(dut.mem_read.value),
        "mem_write": int(dut.mem_write.value),
        "mem_width": int(dut.mem_width.value),
        "branch": int(dut.branch.value),
        "jump": int(dut.jump.value),
        "wb_sel": int(dut.wb_sel.value),
    }

    context = "{0} ({1})".format(_hex32(word), source)

    # Focal observation: the write side of the memory interface is requested.
    assert observed["mem_write"] == 1, (
        "store word {0} must request a memory write: expected mem_write = 1, "
        "observed {1}".format(context, observed["mem_write"])
    )

    # Focal contrast: the register commit is suppressed while writing.
    assert observed["reg_write"] == 0, (
        "store word {0} must not commit a register: expected reg_write = 0, "
        "observed {1}".format(context, observed["reg_write"])
    )

    # Cross-signal invariants 1 and 2 are exercised non-trivially on this word.
    assert not (observed["mem_read"] == 1 and observed["mem_write"] == 1), (
        "mem_read and mem_write must never both be active for {0}: observed "
        "mem_read = {1}, mem_write = {2}".format(
            context, observed["mem_read"], observed["mem_write"])
    )
    assert not (observed["reg_write"] == 1 and observed["mem_write"] == 1), (
        "reg_write and mem_write must never both be active for {0}: observed "
        "reg_write = {1}, mem_write = {2}".format(
            context, observed["reg_write"], observed["mem_write"])
    )

    # Reserved encodings must not appear.
    assert observed["alu_op"] <= 0xA, (
        "alu_op reserved codes 0xB..0xF must never be emitted for {0}: "
        "expected alu_op <= 0xA, observed {1}".format(
            context, _format("alu_op", observed["alu_op"]))
    )
    assert observed["mem_width"] != 0x3, (
        "mem_width = 0x3 is unreachable for {0}: observed {1}".format(
            context, _format("mem_width", observed["mem_width"]))
    )

    # Remaining decode expectations of the store class.
    expected = {
        "mem_read": 0,
        "wb_sel": 0,
        "alu_src": 1,
        "alu_op": 0x0,
        "mem_width": 0x2,
        "branch": 0,
        "jump": 0,
    }
    for name in ("mem_read", "wb_sel", "alu_src", "alu_op", "mem_width",
                 "branch", "jump"):
        assert observed[name] == expected[name], (
            "{0}: {1} expected {2}, observed {3}".format(
                context, name, _format(name, expected[name]),
                _format(name, observed[name]))
        )

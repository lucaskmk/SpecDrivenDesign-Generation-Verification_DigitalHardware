"""Standalone Cocotb witness for entity `ctrl`: JAL asserts the jump enable.

New-case coverage: the unconditional control-transfer decode class
(opcode 1101111, `jal`) drives `jump` from its universally observed '0'
to '1' for the first time. The remaining outputs are the context tuple
of already-witnessed causal relations (register commit, immediate ALU
operand, ADD selector, ALU write-back, inactive branch/memory controls)
and are not counted as new evidence.

The DUT is purely combinational: no clock, no reset. The single input
port `instr` is driven with one stable, legal RV32I instruction word
produced from assembly source by the local `assemble_rv32i` helper.
"""

import re

import cocotb
from cocotb.triggers import Timer


def _parse_register(token):
    """Parse an `xN` register operand into its index."""
    token = token.strip()
    match = re.fullmatch(r"x(\d+)", token)
    if match is None:
        raise ValueError(f"unsupported register operand {token!r}")
    index = int(match.group(1))
    if not 0 <= index <= 31:
        raise ValueError(f"register index out of range: {index}")
    return index


def _parse_immediate(token):
    """Parse an integer immediate operand (decimal or 0x-hex)."""
    return int(token.strip(), 0)


def _encode_line(line, labels, pc):
    """Encode one supported RV32I assembly line into a 32-bit word."""
    match = re.match(r"^(\w+)\s+(.*)$", line)
    if match is None:
        raise ValueError(f"cannot parse instruction line {line!r}")
    mnemonic = match.group(1)
    operands = [operand.strip() for operand in match.group(2).split(",")]

    if mnemonic == "jal":
        rd = _parse_register(operands[0])
        offset = labels[operands[1]] - pc
        word = 0x6F                                # opcode 1101111
        word |= (rd & 0x1F) << 7                   # rd field
        word |= ((offset >> 20) & 0x1) << 31       # imm[20], sign extension
        word |= ((offset >> 1) & 0x3FF) << 21      # imm[10:1]
        word |= ((offset >> 11) & 0x1) << 20       # imm[11]
        word |= ((offset >> 12) & 0xFF) << 12      # imm[19:12]
        return word & 0xFFFFFFFF

    if mnemonic == "addi":
        rd = _parse_register(operands[0])
        rs1 = _parse_register(operands[1])
        immediate = _parse_immediate(operands[2])
        word = 0x13                                # opcode 0010011
        word |= 0x0 << 12                          # funct3 000
        word |= (rs1 & 0x1F) << 15                 # rs1 field
        word |= (rd & 0x1F) << 7                   # rd field
        word |= (immediate & 0xFFF) << 20          # I-type immediate
        return word & 0xFFFFFFFF

    raise ValueError(f"unsupported mnemonic {mnemonic!r}")


def assemble_rv32i(source):
    """Assemble a tiny RV32I subset; return one 32-bit word per instruction.

    Supports `label:` definitions, `jal rd, label` and `addi rd, rs1, imm`.
    Addresses advance by four bytes per instruction, starting at 0x0.
    """
    labels = {}
    pending = []
    address = 0
    for raw_line in source.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        label_match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*)$", line)
        if label_match is not None:
            labels[label_match.group(1)] = address
            line = label_match.group(2).strip()
        if not line:
            continue
        pending.append((address, line))
        address += 4
    return [_encode_line(line, labels, instruction_pc)
            for instruction_pc, line in pending]


@cocotb.test()
async def test_jal_asserts_jump_enable(dut):
    """Unconditional-jump class: `jump` is asserted ('1') for `jal`.

    Stimulus: one legal RV32I `jal x31, <target>` word assembled from
    source and driven onto `instr`. Focal fact: `jump = '1'`. Context
    (already witnessed elsewhere, repeated here only as the causal
    surround of the focal edge): reg_write='1', alu_src='1',
    alu_op='0000', wb_sel='0', branch/mem_read/mem_write inactive,
    mem_width='00'.
    """
    source = """
start:  jal x31, done
done:
"""
    words = assemble_rv32i(source)
    assert len(words) == 1, (
        f"assembler must produce exactly one instruction word, got {len(words)}"
    )
    instr_word = words[0]

    # Stimulus sanity: legal JAL encoding with a non-zero destination index.
    assert (instr_word & 0x7F) == 0x6F, (
        "assembled word must carry opcode 1101111 (JAL): "
        f"expected 0x6F, observed 0x{instr_word & 0x7F:02X}"
    )
    assert ((instr_word >> 7) & 0x1F) == 31, (
        "stimulus must use the non-zero destination index x31"
    )

    # Drive the only input port to a known, stable value.
    dut.instr.value = instr_word

    # Purely combinational DUT: outputs settle within the same time step.
    await Timer(1, unit="ns")

    # Focal fact: the jump enable moves from '0' to '1'.
    observed_jump = int(dut.jump.value)
    assert observed_jump == 1, (
        f"instr = 0x{instr_word:08X} (jal x31, <target>) must assert jump: "
        f"expected jump = 1, observed {observed_jump}"
    )

    # Context tuple: relations already witnessed by earlier suite members.
    context = (
        ("reg_write", int(dut.reg_write.value), 0x1, "link-value register commit"),
        ("alu_src", int(dut.alu_src.value), 0x1, "immediate ALU operand select"),
        ("alu_op", int(dut.alu_op.value), 0x0, "ADD selector 0000"),
        ("wb_sel", int(dut.wb_sel.value), 0x0, "ALU result write-back, not load data"),
        ("branch", int(dut.branch.value), 0x0, "conditional branch inactive"),
        ("mem_read", int(dut.mem_read.value), 0x0, "load inactive"),
        ("mem_write", int(dut.mem_write.value), 0x0, "store inactive"),
        ("mem_width", int(dut.mem_width.value), 0x0, "transfer-size code 00"),
    )
    for port_name, observed_value, expected_value, reason in context:
        assert observed_value == expected_value, (
            f"instr = 0x{instr_word:08X}: {port_name} must be "
            f"{expected_value:#x} ({reason}), observed {observed_value:#x}"
        )

    # Cross-signal invariants witnessed on this single vector.
    # Invariant 3: branch and jump are never both active.
    assert not (
        int(dut.branch.value) == 1 and int(dut.jump.value) == 1
    ), "invariant 3 violated: branch and jump must never both be active"

    # Invariant 11: jump='1' implies reg_write='1', alu_src='1', alu_op='0000'.
    if int(dut.jump.value) == 1:
        assert (
            int(dut.reg_write.value) == 1
            and int(dut.alu_src.value) == 1
            and int(dut.alu_op.value) == 0x0
        ), "invariant 11 violated: jump='1' must imply the commit/immediate/ADD tuple"

    # Reserved alu_op codes and mem_width='11' remain absent.
    assert int(dut.alu_op.value) <= 0xA, (
        f"reserved alu_op codes must never appear: "
        f"observed {int(dut.alu_op.value):#x}"
    )
    assert int(dut.mem_width.value) != 0x3, (
        "mem_width='11' must never appear"
    )

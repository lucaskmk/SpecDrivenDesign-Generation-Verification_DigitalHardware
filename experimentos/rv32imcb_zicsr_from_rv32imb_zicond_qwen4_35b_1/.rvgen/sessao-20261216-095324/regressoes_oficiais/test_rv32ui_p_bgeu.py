import re

import cocotb
from cocotb.triggers import Timer


def _reg(name):
    name = name.strip()
    if not name.startswith("x") or not name[1:].isdigit():
        raise ValueError(f"unsupported register name: {name}")
    value = int(name[1:])
    if not 0 <= value < 32:
        raise ValueError(f"register out of range: {name}")
    return value


def _imm(text):
    return int(text.strip(), 0)


def _encode_lui(rd, imm):
    return ((imm & 0xFFFFF) << 12) | (rd << 7) | 0x37


def _encode_i(rd, rs1, imm, funct3):
    return ((imm & 0xFFF) << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | 0x13


def _encode_s(rs1, rs2, imm, funct3):
    imm &= 0xFFF
    return (
        (((imm >> 5) & 0x7F) << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (funct3 << 12)
        | ((imm & 0x1F) << 7)
        | 0x23
    )


def _encode_b(rs1, rs2, imm, funct3):
    imm &= 0x1FFF
    return (
        (((imm >> 12) & 1) << 31)
        | (((imm >> 5) & 0x3F) << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (funct3 << 12)
        | (((imm >> 11) & 1) << 7)
        | (((imm >> 1) & 0xF) << 8)
        | 0x63
    )


def _encode_j(rd, imm):
    imm &= 0x1FFFFF
    return (
        (((imm >> 20) & 1) << 31)
        | (((imm >> 1) & 0x3FF) << 21)
        | (((imm >> 11) & 1) << 20)
        | (((imm >> 12) & 0xFF) << 12)
        | (rd << 7)
        | 0x6F
    )


def assemble_rv32imcb_zicond_zicsr(source):
    """Minimal local assembler for the legal RV32I source used by this test."""
    items = []
    labels = {}
    addr = 0
    for raw_line in source.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            labels[line[:-1].strip()] = addr
            continue
        match = re.match(r"^([A-Za-z0-9_]+)\s*(.*)$", line)
        if match is None:
            raise ValueError(f"cannot parse line: {line}")
        items.append((addr, match.group(1), match.group(2)))
        addr += 4

    program = []
    for addr, opcode, rest in items:
        if opcode == "lui":
            rd_text, imm_text = [part.strip() for part in rest.split(",")]
            word = _encode_lui(_reg(rd_text), _imm(imm_text))
        elif opcode == "addi":
            rd_text, rs1_text, imm_text = [part.strip() for part in rest.split(",")]
            word = _encode_i(_reg(rd_text), _reg(rs1_text), _imm(imm_text), 0x0)
        elif opcode == "bgeu":
            rs1_text, rs2_text, label = [part.strip() for part in rest.split(",")]
            offset = labels[label] - addr
            word = _encode_b(_reg(rs1_text), _reg(rs2_text), offset, 0x5)
        elif opcode == "sw":
            match = re.match(r"^\s*(x\d+)\s*,\s*(-?\d+)\((x\d+)\)\s*$", rest)
            if match is None:
                raise ValueError(f"cannot parse sw: {rest}")
            rs2 = _reg(match.group(1))
            imm = _imm(match.group(2))
            rs1 = _reg(match.group(3))
            word = _encode_s(rs1, rs2, imm, 0x2)
        elif opcode == "jal":
            rd_text, label = [part.strip() for part in rest.split(",")]
            offset = labels[label] - addr
            word = _encode_j(_reg(rd_text), offset)
        else:
            raise ValueError(f"unsupported instruction in local assembler: {opcode}")
        program.append((addr, word & 0xFFFFFFFF))
    return program


@cocotb.test()
async def test_bgeu_unsigned_branch_selects_taken_store(dut):
    # Focal behavior: BGEU must compare operands as unsigned. With
    # x1 = 0xFFFFFFFF and x2 = 0x00000001, the branch is architecturally taken.
    # The taken path stores 0x00000001 to the tohost-style address; the
    # not-taken path would store 0x00000002 instead.
    source = """
        lui x3, 0x80000
        lui x1, 0xFFFFF
        addi x1, x1, -1
        addi x2, x0, 1
        bgeu x1, x2, taken
        addi x5, x0, 2
        sw x5, 0(x3)
        jal x0, halt
    taken:
        addi x6, x0, 1
        sw x6, 0(x3)
    halt:
        jal x0, halt
    """

    program = assemble_rv32imcb_zicond_zicsr(source)
    rom = {addr: word for addr, word in program}

    # Drive every input port to a known value before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Asynchronous reset: PC is forced to 0 without requiring a clock edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    def fetch_current():
        address = int(dut.instr_addr.value)
        dut.instr_data.value = rom.get(address, 0x00000000)

    fetch_current()
    await Timer(1, unit="ns")

    observed = None
    for _ in range(64):
        # Sample the combinational store transaction during the current cycle,
        # before the rising edge that commits the next architectural state.
        if int(dut.data_write.value) == 1:
            observed = {
                "pc": int(dut.instr_addr.value),
                "addr": int(dut.data_addr.value),
                "width": int(dut.data_width.value),
                "data": int(dut.data_write_data.value),
            }
            break

        # One single-cycle instruction per rising edge.
        dut.clk.value = 1
        await Timer(1, unit="ns")
        dut.clk.value = 0
        await Timer(1, unit="ns")
        fetch_current()
        await Timer(1, unit="ns")

    assert observed is not None, (
        "expected a store transaction from the BGEU program, but data_write never asserted"
    )
    assert observed["pc"] == 0x00000024, (
        f"expected taken-path store PC 0x00000024, observed 0x{observed['pc']:08X}"
    )
    assert observed["addr"] == 0x80000000, (
        f"expected data_addr 0x80000000, observed 0x{observed['addr']:08X}"
    )
    assert observed["width"] == 2, (
        f"expected data_width 2 for a word store, observed {observed['width']}"
    )
    assert observed["data"] == 0x00000001, (
        f"expected data_write_data 0x00000001 for taken BGEU, "
        f"observed 0x{observed['data']:08X}"
    )

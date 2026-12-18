"""Regression for S, B, and J immediate construction.

The reported failure occurred during VHDL compilation, before simulation.
Successful compilation is therefore a prerequisite for these tests.
"""

import cocotb
from cocotb.triggers import Timer


MASK = 0xFFFFFFFF


def encode_sb(immediate):
    imm = immediate & 0xFFF
    return (
        ((imm >> 5) << 25)
        | (0x03 << 20)
        | (0x02 << 15)
        | ((imm & 0x1F) << 7)
        | 0x23
    )


def encode_beq(immediate):
    imm = immediate & 0x1FFF
    return (
        (((imm >> 12) & 0x1) << 31)
        | (((imm >> 5) & 0x3F) << 25)
        | (0x03 << 20)
        | (0x02 << 15)
        | (((imm >> 1) & 0xF) << 8)
        | (((imm >> 11) & 0x1) << 7)
        | 0x63
    )


def encode_jal(immediate, rd=0x05):
    imm = immediate & 0x1FFFFF
    return (
        (((imm >> 20) & 0x1) << 31)
        | (((imm >> 1) & 0x3FF) << 21)
        | (((imm >> 11) & 0x1) << 20)
        | (((imm >> 12) & 0xFF) << 12)
        | (rd << 7)
        | 0x6F
    )


def sign_extend(value, bits):
    sign = 1 << (bits - 1)
    return (value ^ sign) - sign


def reference(rst, pc, instr, rs1, rs2):
    """Independent reference for the SB, BEQ, and JAL cases used here."""
    result = {
        "next_pc": (pc + 0x4) & MASK,
        "rd_write": 0,
        "rd_data": 0x00000000,
        "data_addr": 0x00000000,
        "data_write": 0,
        "data_width": 0x2,
        "data_write_data": rs2,
    }
    if rst:
        return result

    opcode = instr & 0x7F
    if opcode == 0x23:
        immediate = sign_extend(
            ((instr >> 25) & 0x7F) * 0x20 + ((instr >> 7) & 0x1F),
            12,
        )
        result["data_addr"] = (rs1 + immediate) & MASK
        result["data_write"] = 1
        result["data_width"] = 0x0
    elif opcode == 0x63:
        immediate = sign_extend(
            ((instr >> 31) & 0x1) * 0x1000
            + ((instr >> 7) & 0x1) * 0x800
            + ((instr >> 25) & 0x3F) * 0x20
            + ((instr >> 8) & 0xF) * 0x2,
            13,
        )
        if rs1 == rs2:
            result["next_pc"] = (pc + immediate) & MASK
    elif opcode == 0x6F:
        immediate = sign_extend(
            ((instr >> 31) & 0x1) * 0x100000
            + ((instr >> 12) & 0xFF) * 0x1000
            + ((instr >> 20) & 0x1) * 0x800
            + ((instr >> 21) & 0x3FF) * 0x2,
            21,
        )
        result["next_pc"] = (pc + immediate) & MASK
        result["rd_data"] = (pc + 0x4) & MASK
        result["rd_write"] = int(((instr >> 7) & 0x1F) != 0)
    else:
        raise ValueError(f"Unsupported test instruction: 0x{instr:08X}")
    return result


async def check(dut, instr, pc, rs1, rs2, rst=0, anchors=None):
    dut.rst.value = rst
    dut.pc.value = pc
    dut.instr.value = instr
    dut.rs1_data.value = rs1
    dut.rs2_data.value = rs2
    dut.data_read_data.value = 0xA5C37E19
    await Timer(1, unit="ns")

    expected = reference(rst, pc, instr, rs1, rs2)
    if anchors:
        for name, value in anchors.items():
            assert expected[name] == value, (
                f"Reference {name}: expected 0x{value:X}, "
                f"observed 0x{expected[name]:X}"
            )

    for name, value in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == value, (
            f"instr=0x{instr:08X}, {name}: expected 0x{value:X}, "
            f"observed 0x{observed:X}"
        )


@cocotb.test()
async def reported_immediate_construction_failure(dut):
    # Exercise all three immediate formats named in the compilation error.
    await check(
        dut, encode_sb(-0x11), 0x00001000, 0x00000100, 0xA1B2C3D4,
        anchors={"data_addr": 0x000000EF, "data_write": 1},
    )
    await check(
        dut, encode_beq(-0x802), 0x00001000, 0x12345678, 0x12345678,
        anchors={"next_pc": 0x000007FE},
    )
    await check(
        dut, encode_jal(0x80802), 0x00001000, 0x12345678, 0xA1B2C3D4,
        anchors={"next_pc": 0x00081802, "rd_data": 0x00001004},
    )


@cocotb.test()
async def store_immediate_edges(dut):
    offsets = [0x0, 0x7FF, -0x800, -0x1]
    offsets += [1 << bit for bit in range(12)]
    for offset in offsets:
        await check(
            dut, encode_sb(offset), 0xFFFFFFFC,
            0x00000005, 0x89ABCDEF,
        )


@cocotb.test()
async def branch_immediate_edges(dut):
    offsets = [0x0, 0xFFE, -0x1000, -0x2]
    offsets += [1 << bit for bit in range(1, 13)]
    for offset in offsets:
        await check(
            dut, encode_beq(offset), 0xFFFFFFFC,
            0x81234567, 0x81234567,
        )
    await check(
        dut, encode_beq(-0x1000), 0x00001000,
        0x81234567, 0x01234567,
        anchors={"next_pc": 0x00001004},
    )


@cocotb.test()
async def jump_immediate_edges(dut):
    offsets = [0x0, 0xFFFFE, -0x100000, -0x2]
    offsets += [1 << bit for bit in range(1, 21)]
    for offset in offsets:
        await check(
            dut, encode_jal(offset), 0xFFFFFFFC,
            0x12345678, 0x89ABCDEF,
        )
    await check(
        dut, encode_jal(0x0, rd=0x0), 0x00001234,
        0x12345678, 0x89ABCDEF,
        anchors={
            "next_pc": 0x00001234,
            "rd_write": 0,
            "rd_data": 0x00001238,
        },
    )


@cocotb.test()
async def reset_suppresses_store_and_restores_it(dut):
    instruction = encode_sb(-0x1)
    await check(
        dut, instruction, 0xFFFFFFFF, 0x00000000, 0x89ABCDEF,
        rst=0, anchors={"data_addr": 0xFFFFFFFF, "data_write": 1},
    )
    await check(
        dut, instruction, 0xFFFFFFFF, 0x00000000, 0x89ABCDEF,
        rst=1,
        anchors={
            "next_pc": 0x00000003,
            "data_write": 0,
            "data_write_data": 0x89ABCDEF,
        },
    )
    await check(
        dut, instruction, 0xFFFFFFFF, 0x00000000, 0x89ABCDEF,
        rst=0, anchors={"data_addr": 0xFFFFFFFF, "data_write": 1},
    )

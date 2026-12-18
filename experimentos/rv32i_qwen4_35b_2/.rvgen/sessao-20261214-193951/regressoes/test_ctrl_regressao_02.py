"""Regression test for ctrl: rv32ui-p-auipc SUB misdecode.

Failure evidence (immutable):
  rv32ui-p-auipc: riscv-tests reported FAIL; the tohost value encodes the
  internal case; PC=0x000000cc; cycle=43. TEST_CASE(2, a0, 10000, ...) is
  built from `lla a0, 1f + 10000; la t0, 1f; sub a0, a0, t0; li t1, 10000;
  bne a0, t1, fail`. The `sub` was decoded as ADD, so a0 ended up as
  addr(1f)+addr(1f)+10000 instead of 10000 and the branch to fail was
  taken. The decoder must emit alu_sel = 1000 (SUB) for opcode 0110011,
  funct3 000, funct7 0100000.
"""

import cocotb
from cocotb.triggers import Timer


def r_type(opcode, rd, funct3, rs1, rs2, funct7):
    """Assemble an R-type instruction word from its fields."""
    return (
        ((funct7 & 0x7F) << 25)
        | ((rs2 & 0x1F) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    )


def i_type(opcode, rd, funct3, rs1, imm):
    """Assemble an I-type instruction word from its fields."""
    return (
        ((imm & 0xFFF) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    )


def u_type(opcode, rd, imm):
    """Assemble a U-type instruction word from its fields."""
    return (
        ((imm & 0xFFFFF) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    )


async def check_ctrl(dut, instr, *, alu_sel, reg_write, wb_sel, branch_taken,
                     jal, jalr, data_write, data_width, load_sel):
    """Drive one vector on the public ports and check every output."""
    dut.instr.value = instr
    dut.cmp_lt_s.value = 0
    dut.cmp_lt_u.value = 0
    await Timer(1, unit="ns")

    got = int(dut.alu_sel.value)
    assert got == alu_sel, (
        f"alu_sel: expected 0x{alu_sel:X}, observed 0x{got:X} "
        f"for instr 0x{instr:08X}"
    )
    got = int(dut.reg_write.value)
    assert got == reg_write, (
        f"reg_write: expected {reg_write}, observed {got} "
        f"for instr 0x{instr:08X}"
    )
    got = int(dut.wb_sel.value)
    assert got == wb_sel, (
        f"wb_sel: expected 0x{wb_sel:X}, observed 0x{got:X} "
        f"for instr 0x{instr:08X}"
    )
    got = int(dut.branch_taken.value)
    assert got == branch_taken, (
        f"branch_taken: expected {branch_taken}, observed {got} "
        f"for instr 0x{instr:08X}"
    )
    got = int(dut.jal.value)
    assert got == jal, (
        f"jal: expected {jal}, observed {got} for instr 0x{instr:08X}"
    )
    got = int(dut.jalr.value)
    assert got == jalr, (
        f"jalr: expected {jalr}, observed {got} for instr 0x{instr:08X}"
    )
    got = int(dut.data_write.value)
    assert got == data_write, (
        f"data_write: expected {data_write}, observed {got} "
        f"for instr 0x{instr:08X}"
    )
    got = int(dut.data_width.value)
    assert got == data_width, (
        f"data_width: expected 0x{data_width:X}, observed 0x{got:X} "
        f"for instr 0x{instr:08X}"
    )
    got = int(dut.load_sel.value)
    assert got == load_sel, (
        f"load_sel: expected 0x{load_sel:X}, observed 0x{got:X} "
        f"for instr 0x{instr:08X}"
    )


@cocotb.test()
async def test_ctrl_auipc_sub_regression(dut):
    # Exact failure evidence: rv32ui-p-auipc TEST_CASE(2, a0, 10000).
    # `sub a0, a0, t0` (opcode 0110011, funct3 000, funct7 0100000) must
    # decode to alu_sel = 1000 (SUB), not 0000 (ADD).
    sub_instr = r_type(0x33, rd=1, funct3=0x0, rs1=2, rs2=3, funct7=0x20)
    await check_ctrl(
        dut, sub_instr,
        alu_sel=0x8, reg_write=1, wb_sel=0x0, branch_taken=0,
        jal=0, jalr=0, data_write=0, data_width=0x0, load_sel=0x7,
    )

    # Edge case 1: ADD shares funct3 000 with SUB but has funct7 0000000;
    # it must stay alu_sel = 0000 so the two are distinguishable.
    add_instr = r_type(0x33, rd=1, funct3=0x0, rs1=2, rs2=3, funct7=0x00)
    await check_ctrl(
        dut, add_instr,
        alu_sel=0x0, reg_write=1, wb_sel=0x0, branch_taken=0,
        jal=0, jalr=0, data_write=0, data_width=0x0, load_sel=0x7,
    )

    # Edge case 2: SRA (funct3 101, funct7 0100000) must decode to
    # alu_sel = 1001, not 0101 (SRL); same funct7 = 0x20 classification.
    sra_instr = r_type(0x33, rd=1, funct3=0x5, rs1=2, rs2=3, funct7=0x20)
    await check_ctrl(
        dut, sra_instr,
        alu_sel=0x9, reg_write=1, wb_sel=0x0, branch_taken=0,
        jal=0, jalr=0, data_write=0, data_width=0x0, load_sel=0x7,
    )

    # Edge case 3: SRL (funct3 101, funct7 0000000) must stay alu_sel = 0101.
    srl_instr = r_type(0x33, rd=1, funct3=0x5, rs1=2, rs2=3, funct7=0x00)
    await check_ctrl(
        dut, srl_instr,
        alu_sel=0x5, reg_write=1, wb_sel=0x0, branch_taken=0,
        jal=0, jalr=0, data_write=0, data_width=0x0, load_sel=0x7,
    )

    # Edge case 4: SRAI (opcode 0010011, funct3 101, instr[31:25] = 0100000)
    # must decode to alu_sel = 1001, not 0101 (SRLI).
    srai_instr = i_type(0x13, rd=1, funct3=0x5, rs1=2, imm=0x401)
    await check_ctrl(
        dut, srai_instr,
        alu_sel=0x9, reg_write=1, wb_sel=0x0, branch_taken=0,
        jal=0, jalr=0, data_write=0, data_width=0x0, load_sel=0x7,
    )

    # Edge case 5: SRLI (opcode 0010011, funct3 101, instr[31:25] = 0000000)
    # must stay alu_sel = 0101.
    srli_instr = i_type(0x13, rd=1, funct3=0x5, rs1=2, imm=0x001)
    await check_ctrl(
        dut, srli_instr,
        alu_sel=0x5, reg_write=1, wb_sel=0x0, branch_taken=0,
        jal=0, jalr=0, data_write=0, data_width=0x0, load_sel=0x7,
    )

    # Edge case 6: AUIPC (opcode 0010111), the instruction class of the
    # failing rv32ui-p-auipc case, must decode to alu_sel = 0000 with
    # reg_write = 1 and wb_sel = 00.
    auipc_instr = u_type(0x17, rd=1, imm=0x00001)
    await check_ctrl(
        dut, auipc_instr,
        alu_sel=0x0, reg_write=1, wb_sel=0x0, branch_taken=0,
        jal=0, jalr=0, data_write=0, data_width=0x0, load_sel=0x7,
    )

    # Edge case 7: reserved SLL (opcode 0110011, funct3 001,
    # funct7 0100000) must produce the no-effect default vector.
    reserved_sll = r_type(0x33, rd=1, funct3=0x1, rs1=2, rs2=3, funct7=0x20)
    await check_ctrl(
        dut, reserved_sll,
        alu_sel=0x0, reg_write=0, wb_sel=0x0, branch_taken=0,
        jal=0, jalr=0, data_write=0, data_width=0x0, load_sel=0x7,
    )

"""Cocotb witness for the JAL opcode-class decode of `control_unit`.

Focal behavior: decoding one legal JAL instruction (opcode 0x6F) yields the
JAL control vector on the 13 public outputs. The instruction word is produced
by the real assembler (`assemble_rv32i`); no field is hand-encoded here.
"""

import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


# Expected JAL decode vector (contract, opcode 0x6F):
#   reg_write=1, mem_write=0, alu_src_a_pc=1, alu_src_b_imm=1,
#   alu_op=0000, wb_sel=10, imm_sel=100,
#   is_jal=1, is_jalr=0, is_branch=0, is_load=0, is_store=0, illegal=0
JAL_EXPECTED = (1, 0, 1, 1, 0x0, 0x2, 0x4, 1, 0, 0, 0, 0, 0)

JAL_OPCODE = 0x6F


def observe_controls(dut):
    """Read the 13 public control outputs as integers."""
    return (
        int(dut.reg_write.value),
        int(dut.mem_write.value),
        int(dut.alu_src_a_pc.value),
        int(dut.alu_src_b_imm.value),
        int(dut.alu_op.value),
        int(dut.wb_sel.value),
        int(dut.imm_sel.value),
        int(dut.is_jal.value),
        int(dut.is_jalr.value),
        int(dut.is_branch.value),
        int(dut.is_load.value),
        int(dut.is_store.value),
        int(dut.illegal.value),
    )


@cocotb.test()
async def test_jal_decode(dut):
    # Legal JAL with a canonical destination register (x21) and a non-zero
    # J-type immediate produced by the assembler via a label.
    program = assemble_rv32i(
        """
        jal x21, done
        addi x1, x0, 1
        addi x2, x0, 2
        done: jal x0, done
        """
    )
    jal_word = program[0] & 0xFFFFFFFF

    # Sanity: the assembler really emitted a JAL.
    assert (jal_word & 0x7F) == JAL_OPCODE, (
        f"expected JAL opcode 0x{JAL_OPCODE:02X}, "
        f"got instruction 0x{jal_word:08X}"
    )

    dut.instr.value = jal_word
    await Timer(1, unit="ns")

    observed = observe_controls(dut)
    assert observed == JAL_EXPECTED, (
        f"JAL decode mismatch for instr=0x{jal_word:08X}: "
        f"expected {JAL_EXPECTED}, observed {observed}"
    )

    # Combinational, stateless: re-applying the same word must reproduce the
    # exact same decode vector with no clock edge in between.
    dut.instr.value = jal_word
    await Timer(1, unit="ns")

    observed_again = observe_controls(dut)
    assert observed_again == JAL_EXPECTED, (
        f"JAL decode not stable for instr=0x{jal_word:08X}: "
        f"expected {JAL_EXPECTED}, observed {observed_again}"
    )

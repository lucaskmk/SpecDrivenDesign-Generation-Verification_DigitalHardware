import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


async def _observe(dut):
    """Read the 13 public control outputs as a tuple of integers."""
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
async def test_auipc_decode(dut):
    """AUIPC (opcode 0x17) decodes to the AUIPC control vector.

    New factor relative to the existing LUI witness: the AUIPC opcode class.
    AUIPC and LUI share reg_write/mem_write/alu_src_b_imm/imm_sel/class flags
    but differ in alu_src_a_pc (1 vs 0) and wb_sel (00 vs 11), so a decode that
    confuses the two opcode classes is detected.
    """
    # Legal AUIPC with canonical rd = x21 and U-type immediate bits.
    program = assemble_rv32i("auipc x21, 0x12345")
    instr_word = program[0]

    dut.instr.value = instr_word
    # Purely combinational: allow propagation, no clock edge.
    await Timer(1, unit="ns")

    observed = await _observe(dut)
    expected = (
        1,      # reg_write
        0,      # mem_write
        1,      # alu_src_a_pc  (operand A = PC)
        1,      # alu_src_b_imm (operand B = U immediate)
        0x0,    # alu_op = 0000 (ADD)
        0x0,    # wb_sel = 00   (write ALU result)
        0x3,    # imm_sel = 011 (U format)
        0,      # is_jal
        0,      # is_jalr
        0,      # is_branch
        0,      # is_load
        0,      # is_store
        0,      # illegal
    )
    assert observed == expected, (
        "AUIPC decode mismatch: expected "
        f"{expected}, observed {observed} for instr=0x{instr_word:08X}"
    )

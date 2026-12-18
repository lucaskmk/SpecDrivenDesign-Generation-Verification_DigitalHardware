import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_jalr_decode(dut):
    # JALR opcode class (0x67): assemble a legal JALR with a canonical
    # destination register (x5) and a non-zero I-type immediate (8).
    program = assemble_rv32i("jalr x5, x6, 8")
    instr_word = next(iter(program.values()))

    # control_unit is purely combinational: drive instr, wait one
    # combinational delay, then read the 13 control outputs. No clock edge.
    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    observed = (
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
    expected = (1, 0, 0, 1, 0x0, 0x2, 0x0, 0, 1, 0, 0, 0, 0)
    assert observed == expected, (
        f"JALR decode mismatch: expected {expected}, observed {observed}"
    )

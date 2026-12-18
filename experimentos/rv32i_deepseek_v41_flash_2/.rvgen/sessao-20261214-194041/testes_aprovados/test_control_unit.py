import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lui_decode(dut):
    # LUI: opcode=0x37, rd=21, rs1=10, rs2=25, funct3=0, funct7=0
    dut.instr.value = 0x01950AB7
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
    expected = (1, 0, 0, 1, 0x0, 0x3, 0x3, 0, 0, 0, 0, 0, 0)
    assert observed == expected, (
        f"LUI decode mismatch: expected {expected}, observed {observed}"
    )

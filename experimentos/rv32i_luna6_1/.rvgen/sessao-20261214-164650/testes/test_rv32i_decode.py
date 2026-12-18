import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lbu_decode(dut):
    dut.instr.value = 0x00004083  # LBU x1, 0(x0)
    await Timer(1, unit="ns")

    observed = (
        int(dut.reg_write.value),
        int(dut.mem_write.value),
        int(dut.alu_a_pc.value),
        int(dut.alu_b_imm.value),
        int(dut.alu_op.value),
        int(dut.wb_sel.value),
        int(dut.branch.value),
        int(dut.jump.value),
        int(dut.jalr.value),
        int(dut.data_width.value),
        int(dut.load_unsigned.value),
    )
    expected = (1, 0, 0, 1, 0x0, 0x1, 0, 0, 0, 0x0, 1)
    assert observed == expected, f"Expected {expected}, observed {observed}"

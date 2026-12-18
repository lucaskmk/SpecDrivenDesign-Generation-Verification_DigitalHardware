import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_lb_signed_byte_load_decode(dut):
    program = assemble_rv32i("lb x1, 0(x0)")
    dut.instr.value = program[0]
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
    expected = (1, 0, 0, 1, 0x0, 0x1, 0, 0, 0, 0x0, 0)
    assert observed == expected, f"Expected {expected}, observed {observed}"

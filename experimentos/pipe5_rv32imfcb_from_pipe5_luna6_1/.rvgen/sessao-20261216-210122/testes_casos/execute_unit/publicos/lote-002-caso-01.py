import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


MASK32 = 0xFFFFFFFF


@cocotb.test()
async def test_addi_x0_still_asserts_reg_write(dut):
    program = assemble_rv32imb_zicond("addi x0, x0, 1")

    dut.instr.value = int(program[0]) & MASK32
    dut.pc.value = 0x00000000
    dut.valid.value = 1
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.div_result.value = 0x00000000

    await Timer(1, unit="ns")

    reg_write = int(dut.reg_write.value)
    assert reg_write == 1, f"expected reg_write 1, observed {reg_write}"

    rd_addr = int(dut.rd_addr.value)
    assert rd_addr == 0x0, f"expected rd_addr 0x0, observed 0x{rd_addr:x}"

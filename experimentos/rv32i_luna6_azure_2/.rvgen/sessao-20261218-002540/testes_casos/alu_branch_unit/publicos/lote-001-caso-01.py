import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_add_does_not_take_branch(dut):
    program = assemble_rv32i("add x3, x1, x2")

    dut.instr.value = program[0]
    dut.rs1_data.value = 0x00000005
    dut.rs2_data.value = 0x00000007
    dut.imm_i.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.branch_taken.value)
    assert observed == 0, (
        f"Expected branch_taken 0, observed {observed}"
    )

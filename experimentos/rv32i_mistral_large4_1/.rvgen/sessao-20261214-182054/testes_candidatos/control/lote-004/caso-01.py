import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def branch_opcode_asserts_branch(dut):
    # Legal RV32I B-type branch with a resolvable label target.
    program = assemble_rv32i(
        "beq x5, x6, branch_target\n"
        "addi x7, x0, 1\n"
        "branch_target: addi x8, x0, 2\n"
    )
    branch_word = program[0]  # first assembled instruction is the branch at pc 0

    # Drive only the declared public input port.
    dut.instr.value = branch_word
    await Timer(1, unit="ns")

    # Focal observation: a valid B-type branch marks the branch control output.
    assert int(dut.branch.value) == 1, (
        f"branch expected 1 for legal B-type branch, got {dut.branch.value}"
    )

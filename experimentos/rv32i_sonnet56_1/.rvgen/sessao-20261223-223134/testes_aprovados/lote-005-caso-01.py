import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def op_class_instr30_selects_sub_alu_op(dut):
    """For an OP-class instruction, instr(30) must drive alu_op bit 3 (SUB)."""
    program = assemble_rv32i("sub x1, x2, x3")
    instr = program[0]

    dut.instr.value = instr
    await Timer(1, unit="ns")

    observed = int(dut.alu_op.value)
    assert observed == 0x8, (
        f"instr=0x{instr:08X} (sub x1, x2, x3) output alu_op: "
        f"expected 0x8 (SUB), observed 0x{observed:X}"
    )

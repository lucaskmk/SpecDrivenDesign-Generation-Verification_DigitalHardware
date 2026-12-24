import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def addi_with_instr30_set_stays_add(dut):
    """OP-IMM outside the right-shift group must not let instr(30) select SUB."""
    program = assemble_rv32i("addi x1, x2, -1")
    instr = program[0]

    # Guard the stimulus: without bit 30 set, the case would prove nothing.
    assert (instr >> 30) & 0x1 == 0x1, (
        f"stimulus instr=0x{instr:08X}: expected instruction bit 30 to be 1"
    )

    dut.instr.value = instr
    await Timer(1, unit="ns")

    observed = int(dut.alu_op.value)
    assert observed == 0x0, (
        f"instr=0x{instr:08X} output alu_op: expected 0x0 (ADD), "
        f"observed 0x{observed:X}"
    )

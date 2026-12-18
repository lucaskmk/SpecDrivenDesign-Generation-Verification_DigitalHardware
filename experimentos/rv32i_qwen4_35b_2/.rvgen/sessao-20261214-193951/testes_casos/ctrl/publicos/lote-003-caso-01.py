import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_ctrl_jal_select(dut):
    # Assemble a legal RV32I JAL instruction with a non-zero destination register (x1)
    # and a label target. The stimulus word comes exclusively from legal assembly source.
    program = assemble_rv32i('jal x1, target\ntarget: jal x0, target')

    # Fetch the JAL instruction word from the assembled program.
    # ctrl is stateless and has no PC port; use the instruction at the lowest PC.
    instr_word = program[min(program.keys())]

    # Drive the JAL instruction word and both comparison flags to defined levels.
    # The comparison flags are don't-care for the JAL class but must be driven.
    dut.instr.value = instr_word
    dut.cmp_lt_s.value = 0
    dut.cmp_lt_u.value = 0

    # Allow combinational logic to settle (ctrl is purely combinational, zero clocked latency).
    await Timer(1, unit="ns")

    # Focal assertion: the dedicated jump select output 'jal' must be asserted
    # for a JAL-class opcode. This is the sole newly-covered causal witness.
    assert int(dut.jal.value) == 1, (
        f"Expected jal=1 for JAL-class instruction, observed jal={int(dut.jal.value)}"
    )

    # Defined-value sanity sampling: log remaining outputs for observability.
    # These are logged but NOT asserted as newly covered points per the plan.
    dut._log.info("JAL decode sanity sampling (logged, not counted as coverage):")
    dut._log.info(f"  jalr         = {int(dut.jalr.value)}")
    dut._log.info(f"  reg_write    = {int(dut.reg_write.value)}")
    dut._log.info(f"  wb_sel       = {int(dut.wb_sel.value)}")
    dut._log.info(f"  branch_taken = {int(dut.branch_taken.value)}")
    dut._log.info(f"  data_write   = {int(dut.data_write.value)}")
    dut._log.info(f"  alu_sel      = {int(dut.alu_sel.value)}")
    dut._log.info(f"  data_width   = {int(dut.data_width.value)}")
    dut._log.info(f"  load_sel     = {int(dut.load_sel.value)}")

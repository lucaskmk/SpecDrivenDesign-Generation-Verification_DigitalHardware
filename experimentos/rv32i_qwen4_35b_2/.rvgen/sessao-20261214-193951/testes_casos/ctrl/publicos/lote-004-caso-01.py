import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_ctrl_jalr_select(dut):
    # Focal causal point: a JALR-class instruction (the defined register-indirect
    # jump, opcode 1100111 / funct3 000) asserts the dedicated `jalr` output.
    #
    # The stimulus word comes from legal RV32I assembly source only: a
    # register-indirect jump with a non-zero destination register (x5) and a
    # register base operand (x2). No instruction word is hand-encoded.
    program = assemble_rv32i('jalr x5, x2, 8')
    # This program holds the single JALR instruction at PC 0; fetch its word.
    instr_word = program[0]

    # Drive every input port to a defined level. `ctrl` is purely combinational
    # and stateless, so there is no reset to apply; initialization is complete
    # once all three inputs are driven. The comparison flags are don't-care for
    # JALR but are given defined values here.
    dut.instr.value = instr_word
    dut.cmp_lt_s.value = 0
    dut.cmp_lt_u.value = 0

    # Let the combinational decoder settle (zero clocked latency).
    await Timer(1, unit="ns")

    # Sample all nine outputs in the settled state.
    alu_sel = dut.alu_sel.value
    reg_write = dut.reg_write.value
    wb_sel = dut.wb_sel.value
    branch_taken = dut.branch_taken.value
    jal = dut.jal.value
    jalr = dut.jalr.value
    data_write = dut.data_write.value
    data_width = dut.data_width.value
    load_sel = dut.load_sel.value

    # Sole focal assertion for this new case: the JALR class asserts jalr = '1'.
    # The other eight outputs above are sampled for defined-value sanity only
    # and are deliberately not asserted here as newly covered points.
    assert int(jalr) == 1, (
        f"Expected jalr=1 for a JALR-class instruction, observed {jalr}"
    )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_ctrl_beq_deasserts_reg_write(dut):
    # Focal behavior: an instruction of the non-register-writing class
    # (a conditional branch) drives reg_write to 0, completing the
    # instruction-class -> reg_write partition for the non-writer side.
    # ctrl is a purely combinational decoder with no clk or rst port, so
    # there is no clock or reset handling here; driving all inputs to
    # known values initializes the observation deterministically.

    # Legal RV32I conditional-branch source: BEQ with distinguishable
    # non-zero register operands (x1, x2) and a label as the branch
    # target. The BEQ is the first instruction of the program, so its
    # word is fetched at PC 0x00000000.
    program = assemble_rv32i(
        "beq x1, x2, target\n"
        "target: addi x1, x1, 1\n"
    )
    beq_instr = program[0]

    # Drive every input port to a known value: the branch instruction word
    # plus both comparison flags at defined levels (cmp_lt_s = 1,
    # cmp_lt_u = 0).
    dut.instr.value = beq_instr
    dut.cmp_lt_s.value = 1
    dut.cmp_lt_u.value = 0

    # The decoder settles combinationally; allow one short delta before
    # sampling the outputs.
    await Timer(1, unit="ns")

    # Only newly covered point of this case: reg_write must be 0 for the
    # non-register-writing branch class.
    assert int(dut.reg_write.value) == 0, (
        f"Expected reg_write=0 for BEQ (non-register-writing class), "
        f"observed {dut.reg_write.value}"
    )

    # Defined-value sanity sampling of the remaining outputs. These are
    # only sampled here (not asserted); reg_write is the sole assertion
    # and the sole newly covered point of this case.
    sampled = {
        "alu_sel": dut.alu_sel.value,
        "wb_sel": dut.wb_sel.value,
        "branch_taken": dut.branch_taken.value,
        "jal": dut.jal.value,
        "jalr": dut.jalr.value,
        "data_write": dut.data_write.value,
        "data_width": dut.data_width.value,
        "load_sel": dut.load_sel.value,
    }
    dut._log.info(
        f"Sampled non-focal ctrl outputs for defined-value sanity "
        f"on BEQ vector: {sampled}"
    )

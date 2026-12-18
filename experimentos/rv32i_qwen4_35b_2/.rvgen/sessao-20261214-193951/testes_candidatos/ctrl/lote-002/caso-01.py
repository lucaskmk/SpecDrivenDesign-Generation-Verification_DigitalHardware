import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def fetch_instr_at(program, pc):
    """Return the assembled 32-bit instruction word located at `pc`."""
    for addr, word in program.items():
        try:
            if isinstance(addr, int):
                a = addr
            else:
                a = int(addr, 0)
        except (TypeError, ValueError):
            continue
        if a == pc:
            return int(word, 0) if isinstance(word, str) else int(word)
    raise KeyError(f"no assembled instruction at pc {pc}")


@cocotb.test()
async def test_ctrl_beq_branch_taken(dut):
    # ctrl is a purely combinational decoder with no state, clock or reset;
    # driving defined inputs is the only initialization required.
    #
    # Focal behavior: a BEQ vector reinterprets cmp_lt_s as register
    # equality (the parent-side adaptation), so asserting cmp_lt_s must
    # assert branch_taken. This introduces exactly one new semantic factor
    # (branch_taken); no other factor varies in this case.
    program = assemble_rv32i(
        "beq x1, x2, target\n"
        "target: addi x1, x1, 1\n"
    )
    # ctrl exposes no instruction-address port, so use the first assembled
    # word as the current instruction.
    beq_word = fetch_instr_at(program, 0)

    # Present the BEQ vector: distinct non-zero source registers (x1, x2)
    # and a label branch target.
    dut.instr.value = beq_word
    # Equality reinterpretation asserted on the signed comparison pin.
    dut.cmp_lt_s.value = 1
    # Unsigned comparison flag held at a defined level (ignored by BEQ).
    dut.cmp_lt_u.value = 0

    # Purely combinational: outputs settle in the same delta; one short
    # wait is sufficient before sampling.
    await Timer(1, unit="ns")

    # Sole focal assertion: BEQ is taken while the equality flag is asserted.
    assert dut.branch_taken.value == 1, (
        f"expected branch_taken=1 for BEQ with equality flag asserted, "
        f"got {dut.branch_taken.value}"
    )

    # Defined-value sanity only (not the focal behavior): ctrl fully drives
    # every output, so none of the other eight should be X/Z/U.
    for name in (
        "alu_sel", "reg_write", "wb_sel", "jal", "jalr",
        "data_write", "data_width", "load_sel",
    ):
        val = str(getattr(dut, name).value)
        assert not any(c in val for c in "xXzZuU"), (
            f"{name} is not a defined value: {val!r}"
        )

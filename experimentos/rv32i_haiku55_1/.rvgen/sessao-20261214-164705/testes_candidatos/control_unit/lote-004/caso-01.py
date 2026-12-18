import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


OUTPUT_PORTS = (
    "alu_op",
    "alu_src_a_pc",
    "alu_src_b_imm",
    "reg_we",
    "mem_write",
    "wb_sel",
    "is_branch",
    "is_jal",
    "is_jalr",
)

ALU_SUB = 0x1


async def drive_and_sample(dut, word):
    """Drive a single instruction word, settle combinationally, and sample all outputs."""
    dut.instr.value = word & 0xFFFFFFFF
    await Timer(1, unit="ns")
    observed = {}
    for name in OUTPUT_PORTS:
        observed[name] = int(getattr(dut, name).value)
    return observed


def check_invariants(observed, context):
    """Invariants that must hold for every instruction word."""
    flags = observed["is_branch"] + observed["is_jal"] + observed["is_jalr"]
    assert flags <= 1, (
        f"{context}: at most one of is_branch/is_jal/is_jalr may be high, "
        f"observed is_branch=0x{observed['is_branch']:X}, "
        f"is_jal=0x{observed['is_jal']:X}, is_jalr=0x{observed['is_jalr']:X}"
    )
    assert not (observed["reg_we"] == 1 and observed["mem_write"] == 1), (
        f"{context}: reg_we and mem_write must not both be high, "
        f"observed reg_we=0x{observed['reg_we']:X}, mem_write=0x{observed['mem_write']:X}"
    )


@cocotb.test()
async def test_control_unit_branch_class_asserts_is_branch(dut):
    """BRANCH opcode class: is_branch=1, reg_we=0, mem_write=0, SUB on alu_op,
    rs2 (not immediate) routed to operand B. One representative funct3 (beq)."""

    # Support witness: the ADD reference (add x1, x2, x3) establishes the baseline
    # nine-port vector with reg_we=1 and is_branch=0. Not counted as new coverage.
    add_program = assemble_rv32i("add x1, x2, x3")
    add_word = add_program[0]
    add_obs = await drive_and_sample(dut, add_word)
    check_invariants(add_obs, "ADD reference")
    assert add_obs["is_branch"] == 0x0, (
        f"ADD reference: is_branch expected 0x0, observed 0x{add_obs['is_branch']:X}"
    )
    assert add_obs["reg_we"] == 0x1, (
        f"ADD reference: reg_we expected 0x1, observed 0x{add_obs['reg_we']:X}"
    )

    # Focal stimulus: one conditional branch (beq) with distinct non-zero rs1 and rs2
    # and a non-zero forward offset. The label resolves the offset; no hand encoding.
    branch_program = assemble_rv32i(
        "beq x1, x2, skip\n"
        "add x1, x2, x3\n"
        "skip: add x4, x5, x6"
    )
    branch_pc = 0
    branch_word = branch_program[branch_pc]

    obs = await drive_and_sample(dut, branch_word)
    check_invariants(obs, "BEQ x1, x2, skip")

    # Focal class assertion: BRANCH class asserts is_branch.
    assert obs["is_branch"] == 0x1, (
        f"BEQ: is_branch expected 0x1, observed 0x{obs['is_branch']:X}"
    )

    # Register write and store suppressed for the BRANCH class.
    assert obs["reg_we"] == 0x0, (
        f"BEQ: reg_we expected 0x0, observed 0x{obs['reg_we']:X}"
    )
    assert obs["mem_write"] == 0x0, (
        f"BEQ: mem_write expected 0x0, observed 0x{obs['mem_write']:X}"
    )

    # Other flags remain inactive for a branch.
    assert obs["is_jal"] == 0x0, (
        f"BEQ: is_jal expected 0x0, observed 0x{obs['is_jal']:X}"
    )
    assert obs["is_jalr"] == 0x0, (
        f"BEQ: is_jalr expected 0x0, observed 0x{obs['is_jalr']:X}"
    )

    # Table outputs that accompany the branch: SUB on alu_op, rs2 on operand B,
    # operand A from rs1.
    assert obs["alu_op"] == ALU_SUB, (
        f"BEQ: alu_op expected 0x{ALU_SUB:X} (SUB), observed 0x{obs['alu_op']:X}"
    )
    assert obs["alu_src_b_imm"] == 0x0, (
        f"BEQ: alu_src_b_imm expected 0x0 (rs2 on operand B), observed 0x{obs['alu_src_b_imm']:X}"
    )
    assert obs["alu_src_a_pc"] == 0x0, (
        f"BEQ: alu_src_a_pc expected 0x0 (rs1 on operand A), observed 0x{obs['alu_src_a_pc']:X}"
    )

    # Invariants on the branch sample.
    check_invariants(obs, "BEQ invariants")

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


# Output port names of control_unit, in declaration order.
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


def read_outputs(dut):
    """Sample all nine declared output ports as integers."""
    return {name: int(getattr(dut, name).value) for name in OUTPUT_PORTS}


def add_reference_outputs():
    """Expected outputs of the ADD (OP, funct3 000, funct7 0000000) reference.

    Taken from the per-instruction output table of control_unit:
    add -> ALU ADD (0000), A_PC 0, B_IMM 0, WE 1, MW 0, WB 00, BR 0, JAL 0, JALR 0.
    """
    return {
        "alu_op": 0x0,
        "alu_src_a_pc": 0,
        "alu_src_b_imm": 0,
        "reg_we": 1,
        "mem_write": 0,
        "wb_sel": 0x0,
        "is_branch": 0,
        "is_jal": 0,
        "is_jalr": 0,
    }


def addi_expected_outputs():
    """Expected outputs of ADDI (OP-IMM, funct3 000).

    Identical to the ADD reference except alu_src_b_imm, which selects the
    I-format immediate as operand B. alu_op stays ADD, alu_src_a_pc stays 0,
    reg_we stays 1, and every other output matches the ADD reference.
    """
    expected = add_reference_outputs()
    expected["alu_src_b_imm"] = 1
    return expected


def check_outputs(observed, expected, label):
    """Compare all nine output ports against the oracle exactly."""
    for name in OUTPUT_PORTS:
        assert observed[name] == expected[name], (
            f"{label}: {name} expected {expected[name]}, observed {observed[name]}"
        )


@cocotb.test()
async def test_control_unit_addi_selects_immediate_operand_b(dut):
    """OP-IMM ADDI routes the I immediate to operand B (alu_src_b_imm = 1).

    Support: the register-register ADD reference (lote-001-caso-01) with
    distinct non-zero rd, rs1, rs2 establishes the baseline outputs.
    Focal: the immediate-form counterpart with the same funct3 and register
    fields, differing only in the opcode class (OP -> OP-IMM).
    Combinational unit: no clock and no reset are driven.
    """
    # Legal source assembled by rvgen; the single instruction sits at PC 0.
    add_program = assemble_rv32i("add x1, x2, x3")
    addi_program = assemble_rv32i("addi x1, x2, 5")
    add_word = add_program[0]
    addi_word = addi_program[0]

    # Support baseline: ADD reference outputs (all nine ports).
    dut.instr.value = add_word
    await Timer(1, unit="ns")
    add_observed = read_outputs(dut)
    check_outputs(add_observed, add_reference_outputs(), "ADD reference")

    # Focal case: ADDI with the same funct3 and register fields.
    dut.instr.value = addi_word
    await Timer(1, unit="ns")
    addi_observed = read_outputs(dut)
    check_outputs(addi_observed, addi_expected_outputs(), "ADDI focal")

    # Public-port witness of the new factor: alu_src_b_imm changes 0 -> 1
    # relative to the ADD reference, and nothing else changes.
    assert add_observed["alu_src_b_imm"] == 0, (
        f"ADD reference alu_src_b_imm expected 0, observed {add_observed['alu_src_b_imm']}"
    )
    assert addi_observed["alu_src_b_imm"] == 1, (
        f"ADDI alu_src_b_imm expected 1, observed {addi_observed['alu_src_b_imm']}"
    )
    for name in OUTPUT_PORTS:
        if name == "alu_src_b_imm":
            continue
        assert addi_observed[name] == add_observed[name], (
            f"ADDI vs ADD: {name} expected unchanged value {add_observed[name]}, "
            f"observed {addi_observed[name]}"
        )

    # Invariant from the contract: reg_we and mem_write are never both high,
    # and at most one of the jump/branch flags is high.
    assert not (addi_observed["reg_we"] == 1 and addi_observed["mem_write"] == 1), (
        "ADDI invariant: reg_we and mem_write must not both be 1"
    )
    flag_sum = addi_observed["is_branch"] + addi_observed["is_jal"] + addi_observed["is_jalr"]
    assert flag_sum <= 1, f"ADDI invariant: at most one flag high, observed count {flag_sum}"

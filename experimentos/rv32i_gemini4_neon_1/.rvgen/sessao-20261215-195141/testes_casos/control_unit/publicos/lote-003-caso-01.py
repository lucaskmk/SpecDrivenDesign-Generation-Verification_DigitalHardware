import cocotb
from cocotb.triggers import Timer

OP_IMM_OPCODE = 0x13

IMM_SEL_I = 0x0
VALID_IMM_SELS = (0x0, 0x1, 0x2, 0x3, 0x4)
VALID_MEM_WIDTHS = (0x0, 0x1, 0x2)

ALU_OP_ADD = 0x0
ALU_OP_SLL = 0x1
ALU_OP_SLT = 0x2
ALU_OP_SLTU = 0x3
ALU_OP_XOR = 0x4
ALU_OP_SRL = 0x5
ALU_OP_OR = 0x6
ALU_OP_AND = 0x7
ALU_OP_SUB = 0x8
ALU_OP_SRA = 0xD

WB_SEL_ALU = 0x0
MEM_WIDTH_BYTE = 0x0


def _read_port_int(port, port_name, context):
    try:
        return int(port.value)
    except ValueError as exc:
        raise AssertionError(
            f"{context}: output port '{port_name}' is undefined; expected a defined logic value"
        ) from exc


def _read_outputs(dut, context):
    return {
        "imm_sel": _read_port_int(dut.imm_sel, "imm_sel", context),
        "alu_op": _read_port_int(dut.alu_op, "alu_op", context),
        "alu_src_a": _read_port_int(dut.alu_src_a, "alu_src_a", context),
        "alu_src_b": _read_port_int(dut.alu_src_b, "alu_src_b", context),
        "reg_write": _read_port_int(dut.reg_write, "reg_write", context),
        "wb_sel": _read_port_int(dut.wb_sel, "wb_sel", context),
        "mem_write": _read_port_int(dut.mem_write, "mem_write", context),
        "mem_width": _read_port_int(dut.mem_width, "mem_width", context),
        "is_branch": _read_port_int(dut.is_branch, "is_branch", context),
        "is_jal": _read_port_int(dut.is_jal, "is_jal", context),
        "is_jalr": _read_port_int(dut.is_jalr, "is_jalr", context),
    }


def _expected_op_imm(alu_op):
    return {
        "imm_sel": IMM_SEL_I,
        "alu_op": alu_op,
        "alu_src_a": 0,
        "alu_src_b": 1,
        "reg_write": 1,
        "wb_sel": WB_SEL_ALU,
        "mem_write": 0,
        "mem_width": MEM_WIDTH_BYTE,
        "is_branch": 0,
        "is_jal": 0,
        "is_jalr": 0,
    }


def _format_outputs(outputs):
    return (
        f"imm_sel=0x{outputs['imm_sel']:X}, alu_op=0x{outputs['alu_op']:X}, "
        f"alu_src_a={outputs['alu_src_a']}, alu_src_b={outputs['alu_src_b']}, "
        f"reg_write={outputs['reg_write']}, wb_sel=0x{outputs['wb_sel']:X}, "
        f"mem_write={outputs['mem_write']}, mem_width=0x{outputs['mem_width']:X}, "
        f"is_branch={outputs['is_branch']}, is_jal={outputs['is_jal']}, is_jalr={outputs['is_jalr']}"
    )


def _assert_global_invariants(observed, context):
    ctrl_flow_count = observed["is_branch"] + observed["is_jal"] + observed["is_jalr"]
    assert ctrl_flow_count <= 1, (
        f"{context}: global invariant violated (control-flow mutual exclusion): "
        f"expected at most 1 asserted among is_branch/is_jal/is_jalr, "
        f"got is_branch={observed['is_branch']}, is_jal={observed['is_jal']}, is_jalr={observed['is_jalr']}"
    )
    assert not (observed["reg_write"] == 1 and observed["mem_write"] == 1), (
        f"{context}: global invariant violated (reg_write/mem_write mutual exclusion): "
        f"expected reg_write and mem_write not simultaneously 1, "
        f"got reg_write={observed['reg_write']}, mem_write={observed['mem_write']}"
    )
    assert observed["mem_width"] in VALID_MEM_WIDTHS, (
        f"{context}: global invariant violated (valid mem_width): "
        f"expected one of (0x0, 0x1, 0x2), got mem_width=0x{observed['mem_width']:X}"
    )
    assert observed["imm_sel"] in VALID_IMM_SELS, (
        f"{context}: global invariant violated (valid imm_sel): "
        f"expected one of (0x0, 0x1, 0x2, 0x3, 0x4), got imm_sel=0x{observed['imm_sel']:X}"
    )


async def _drive_and_check(dut, instr_name, funct3, funct7, expected_alu_op):
    context = (
        f"{instr_name} (opcode=0x{OP_IMM_OPCODE:02X}, "
        f"funct3=0x{funct3:X}, funct7=0x{funct7:02X})"
    )
    dut.opcode.value = OP_IMM_OPCODE
    dut.funct3.value = funct3
    dut.funct7.value = funct7

    await Timer(1, unit="ns")

    observed = _read_outputs(dut, context)
    _assert_global_invariants(observed, context)

    expected = _expected_op_imm(expected_alu_op)
    assert observed == expected, (
        f"{context} decode mismatch: "
        f"expected {_format_outputs(expected)}; "
        f"got {_format_outputs(observed)}"
    )
    return observed


@cocotb.test()
async def test_control_unit_op_imm_decode(dut):
    """Verify OP-IMM (opcode=0x13) decoding across all nine legal RV32I immediate-ALU
    instructions, non-shift upper-immediate funct7 invariance, and SRLI/SRAI discrimination.
    """
    non_shift_ops = (
        ("ADDI", 0x0, ALU_OP_ADD),
        ("SLTI", 0x2, ALU_OP_SLT),
        ("SLTIU", 0x3, ALU_OP_SLTU),
        ("XORI", 0x4, ALU_OP_XOR),
        ("ORI", 0x6, ALU_OP_OR),
        ("ANDI", 0x7, ALU_OP_AND),
    )
    # Legal 7-bit upper immediate patterns overlapping funct7 (imm[11:5]):
    # 0x00 (zero), 0x20 (positive with modifier bit), 0x01 (non-zero LSB),
    # 0x40 (negative sign bit), 0x55 (alternating negative), 0x7F (negative -1).
    non_shift_funct7_patterns = (0x00, 0x20, 0x01, 0x40, 0x55, 0x7F)

    observed_alu_ops = {}

    for instr_name, funct3, expected_alu_op in non_shift_ops:
        baseline = await _drive_and_check(
            dut, instr_name, funct3, non_shift_funct7_patterns[0], expected_alu_op
        )
        observed_alu_ops[instr_name] = baseline["alu_op"]

        for funct7 in non_shift_funct7_patterns[1:]:
            observed = await _drive_and_check(
                dut, instr_name, funct3, funct7, expected_alu_op
            )
            assert observed == baseline, (
                f"{instr_name} funct7 invariance mismatch at funct7=0x{funct7:02X}: "
                f"expected baseline {_format_outputs(baseline)}; "
                f"got {_format_outputs(observed)}"
            )
            if instr_name == "ADDI":
                assert observed["alu_op"] != ALU_OP_SUB, (
                    f"ADDI aliased to SUB at funct7=0x{funct7:02X}: "
                    f"expected alu_op=0x{ALU_OP_ADD:X} (not 0x{ALU_OP_SUB:X}), "
                    f"got alu_op=0x{observed['alu_op']:X}"
                )

    shift_ops = (
        ("SLLI", 0x1, 0x00, ALU_OP_SLL),
        ("SRLI", 0x5, 0x00, ALU_OP_SRL),
        ("SRAI", 0x5, 0x20, ALU_OP_SRA),
    )

    for instr_name, funct3, funct7, expected_alu_op in shift_ops:
        observed = await _drive_and_check(
            dut, instr_name, funct3, funct7, expected_alu_op
        )
        observed_alu_ops[instr_name] = observed["alu_op"]

    # Confirm combinational return from SRAI (funct7=0x20) back to SRLI (funct7=0x00)
    # on funct3=0x5 discriminates logical versus arithmetic right shift in both directions.
    srli_after_srai = await _drive_and_check(dut, "SRLI", 0x5, 0x00, ALU_OP_SRL)
    assert srli_after_srai["alu_op"] != observed_alu_ops["SRAI"], (
        f"SRLI and SRAI failed to select distinct alu_op values: "
        f"expected SRLI=0x{ALU_OP_SRL:X} != SRAI=0x{ALU_OP_SRA:X}, "
        f"got SRLI=0x{srli_after_srai['alu_op']:X}, SRAI=0x{observed_alu_ops['SRAI']:X}"
    )

    expected_alu_op_set = {
        ALU_OP_ADD,
        ALU_OP_SLL,
        ALU_OP_SLT,
        ALU_OP_SLTU,
        ALU_OP_XOR,
        ALU_OP_SRL,
        ALU_OP_OR,
        ALU_OP_AND,
        ALU_OP_SRA,
    }
    observed_alu_op_set = set(observed_alu_ops.values())
    assert len(observed_alu_op_set) == 9 and observed_alu_op_set == expected_alu_op_set, (
        f"OP-IMM distinct alu_op set mismatch: "
        f"expected 9 distinct encodings {[f'0x{v:X}' for v in sorted(expected_alu_op_set)]}, "
        f"got {len(observed_alu_op_set)} encodings {[f'0x{v:X}' for v in sorted(observed_alu_op_set)]}"
    )

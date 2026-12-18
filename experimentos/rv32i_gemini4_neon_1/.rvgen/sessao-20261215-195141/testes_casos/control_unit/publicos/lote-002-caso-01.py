import cocotb
from cocotb.triggers import Timer


OPCODE_OP = 0x33

RTYPE_OP_CASES = (
    ("ADD", 0x0, 0x00, 0x0),
    ("SUB", 0x0, 0x20, 0x8),
    ("SLL", 0x1, 0x00, 0x1),
    ("SLT", 0x2, 0x00, 0x2),
    ("SLTU", 0x3, 0x00, 0x3),
    ("XOR", 0x4, 0x00, 0x4),
    ("SRL", 0x5, 0x00, 0x5),
    ("SRA", 0x5, 0x20, 0xD),
    ("OR", 0x6, 0x00, 0x6),
    ("AND", 0x7, 0x00, 0x7),
)


def _read_defined_int(signal, port_name: str, instr_name: str) -> int:
    try:
        return int(signal.value)
    except ValueError as exc:
        raise AssertionError(
            f"{instr_name}: output port '{port_name}' has an undefined logic value"
        ) from exc


def _read_all_outputs(dut, instr_name: str) -> dict[str, int]:
    return {
        "imm_sel": _read_defined_int(dut.imm_sel, "imm_sel", instr_name),
        "alu_op": _read_defined_int(dut.alu_op, "alu_op", instr_name),
        "alu_src_a": _read_defined_int(dut.alu_src_a, "alu_src_a", instr_name),
        "alu_src_b": _read_defined_int(dut.alu_src_b, "alu_src_b", instr_name),
        "reg_write": _read_defined_int(dut.reg_write, "reg_write", instr_name),
        "wb_sel": _read_defined_int(dut.wb_sel, "wb_sel", instr_name),
        "mem_write": _read_defined_int(dut.mem_write, "mem_write", instr_name),
        "mem_width": _read_defined_int(dut.mem_width, "mem_width", instr_name),
        "is_branch": _read_defined_int(dut.is_branch, "is_branch", instr_name),
        "is_jal": _read_defined_int(dut.is_jal, "is_jal", instr_name),
        "is_jalr": _read_defined_int(dut.is_jalr, "is_jalr", instr_name),
    }


def _format_outputs(outputs: dict[str, int]) -> str:
    return (
        f"imm_sel=0x{outputs['imm_sel']:X}, alu_op=0x{outputs['alu_op']:X}, "
        f"alu_src_a={outputs['alu_src_a']}, alu_src_b={outputs['alu_src_b']}, "
        f"reg_write={outputs['reg_write']}, wb_sel=0x{outputs['wb_sel']:X}, "
        f"mem_write={outputs['mem_write']}, mem_width=0x{outputs['mem_width']:X}, "
        f"is_branch={outputs['is_branch']}, is_jal={outputs['is_jal']}, "
        f"is_jalr={outputs['is_jalr']}"
    )


def _assert_global_invariants(observed: dict[str, int], instr_name: str) -> None:
    ctrl_flow_sum = observed["is_branch"] + observed["is_jal"] + observed["is_jalr"]
    assert ctrl_flow_sum <= 1, (
        f"{instr_name}: global invariant violation: expected at most one control-flow "
        f"flag asserted, got is_branch={observed['is_branch']}, "
        f"is_jal={observed['is_jal']}, is_jalr={observed['is_jalr']}"
    )
    assert not (observed["mem_write"] == 1 and observed["reg_write"] == 1), (
        f"{instr_name}: global invariant violation: mem_write and reg_write must not "
        f"both be 1 (got mem_write={observed['mem_write']}, reg_write={observed['reg_write']})"
    )
    assert observed["mem_width"] in (0x0, 0x1, 0x2), (
        f"{instr_name}: global invariant violation: expected mem_width in "
        f"(0x0, 0x1, 0x2), got 0x{observed['mem_width']:X}"
    )
    assert 0x0 <= observed["imm_sel"] <= 0x4, (
        f"{instr_name}: global invariant violation: expected imm_sel in "
        f"0x0..0x4, got 0x{observed['imm_sel']:X}"
    )


@cocotb.test()
async def test_control_unit_rtype_op_decode(dut):
    """Decode all ten legal RV32I R-type OP instructions across all 11 output ports."""
    seen_alu_ops: dict[str, int] = {}

    for instr_name, funct3, funct7, expected_alu_op in RTYPE_OP_CASES:
        dut.opcode.value = OPCODE_OP
        dut.funct3.value = funct3
        dut.funct7.value = funct7

        await Timer(1, unit="ns")

        observed = _read_all_outputs(dut, instr_name)
        _assert_global_invariants(observed, instr_name)

        expected = {
            "imm_sel": 0x0,
            "alu_op": expected_alu_op,
            "alu_src_a": 0,
            "alu_src_b": 0,
            "reg_write": 1,
            "wb_sel": 0x0,
            "mem_write": 0,
            "mem_width": 0x0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 0,
        }

        assert observed == expected, (
            f"{instr_name} decode mismatch "
            f"(opcode=0x{OPCODE_OP:02X}, funct3=0x{funct3:X}, funct7=0x{funct7:02X}): "
            f"expected {_format_outputs(expected)}; got {_format_outputs(observed)}"
        )

        seen_alu_ops[instr_name] = observed["alu_op"]

    assert len(set(seen_alu_ops.values())) == len(RTYPE_OP_CASES), (
        f"Expected {len(RTYPE_OP_CASES)} unique alu_op encodings across R-type OP "
        f"instructions, got {len(set(seen_alu_ops.values()))}: "
        + ", ".join(f"{name}=0x{code:X}" for name, code in seen_alu_ops.items())
    )

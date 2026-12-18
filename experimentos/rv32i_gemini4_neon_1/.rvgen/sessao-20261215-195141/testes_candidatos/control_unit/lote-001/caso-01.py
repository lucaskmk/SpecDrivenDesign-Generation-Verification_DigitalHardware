import cocotb
from cocotb.triggers import Timer


OUTPUT_PORTS = (
    "imm_sel",
    "alu_op",
    "alu_src_a",
    "alu_src_b",
    "reg_write",
    "wb_sel",
    "mem_write",
    "mem_width",
    "is_branch",
    "is_jal",
    "is_jalr",
)

# All nine legal RV32I opcode classes at the (funct3=0x0, funct7=0x00) baseline,
# ordered so every asserted control output is cleared on a subsequent transition.
OPCODE_CLASS_BASELINE = (
    (
        "STORE (SB)",
        0x23,
        {
            "imm_sel": 0x1,
            "alu_op": 0x0,
            "alu_src_a": 0,
            "alu_src_b": 1,
            "reg_write": 0,
            "wb_sel": 0x0,
            "mem_write": 1,
            "mem_width": 0x0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 0,
        },
    ),
    (
        "LOAD (LB)",
        0x03,
        {
            "imm_sel": 0x0,
            "alu_op": 0x0,
            "alu_src_a": 0,
            "alu_src_b": 1,
            "reg_write": 1,
            "wb_sel": 0x1,
            "mem_write": 0,
            "mem_width": 0x0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 0,
        },
    ),
    (
        "BRANCH (BEQ)",
        0x63,
        {
            "imm_sel": 0x2,
            "alu_op": 0x0,
            "alu_src_a": 1,
            "alu_src_b": 1,
            "reg_write": 0,
            "wb_sel": 0x0,
            "mem_write": 0,
            "mem_width": 0x0,
            "is_branch": 1,
            "is_jal": 0,
            "is_jalr": 0,
        },
    ),
    (
        "JAL",
        0x6F,
        {
            "imm_sel": 0x4,
            "alu_op": 0x0,
            "alu_src_a": 1,
            "alu_src_b": 1,
            "reg_write": 1,
            "wb_sel": 0x2,
            "mem_write": 0,
            "mem_width": 0x0,
            "is_branch": 0,
            "is_jal": 1,
            "is_jalr": 0,
        },
    ),
    (
        "JALR",
        0x67,
        {
            "imm_sel": 0x0,
            "alu_op": 0x0,
            "alu_src_a": 0,
            "alu_src_b": 1,
            "reg_write": 1,
            "wb_sel": 0x2,
            "mem_write": 0,
            "mem_width": 0x0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 1,
        },
    ),
    (
        "LUI",
        0x37,
        {
            "imm_sel": 0x3,
            "alu_op": 0x0,
            "alu_src_a": 0,
            "alu_src_b": 0,
            "reg_write": 1,
            "wb_sel": 0x3,
            "mem_write": 0,
            "mem_width": 0x0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 0,
        },
    ),
    (
        "AUIPC",
        0x17,
        {
            "imm_sel": 0x3,
            "alu_op": 0x0,
            "alu_src_a": 1,
            "alu_src_b": 1,
            "reg_write": 1,
            "wb_sel": 0x0,
            "mem_write": 0,
            "mem_width": 0x0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 0,
        },
    ),
    (
        "OP-IMM (ADDI)",
        0x13,
        {
            "imm_sel": 0x0,
            "alu_op": 0x0,
            "alu_src_a": 0,
            "alu_src_b": 1,
            "reg_write": 1,
            "wb_sel": 0x0,
            "mem_write": 0,
            "mem_width": 0x0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 0,
        },
    ),
    (
        "OP (ADD)",
        0x33,
        {
            "imm_sel": 0x0,
            "alu_op": 0x0,
            "alu_src_a": 0,
            "alu_src_b": 0,
            "reg_write": 1,
            "wb_sel": 0x0,
            "mem_write": 0,
            "mem_width": 0x0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 0,
        },
    ),
)


def _format_outputs(sig):
    return (
        f"imm_sel=0x{sig['imm_sel']:X}, alu_op=0x{sig['alu_op']:X}, "
        f"alu_src_a={sig['alu_src_a']}, alu_src_b={sig['alu_src_b']}, "
        f"reg_write={sig['reg_write']}, wb_sel=0x{sig['wb_sel']:X}, "
        f"mem_write={sig['mem_write']}, mem_width=0x{sig['mem_width']:X}, "
        f"is_branch={sig['is_branch']}, is_jal={sig['is_jal']}, "
        f"is_jalr={sig['is_jalr']}"
    )


def _read_outputs(dut, label, opcode):
    raw_ports = {
        "imm_sel": dut.imm_sel,
        "alu_op": dut.alu_op,
        "alu_src_a": dut.alu_src_a,
        "alu_src_b": dut.alu_src_b,
        "reg_write": dut.reg_write,
        "wb_sel": dut.wb_sel,
        "mem_write": dut.mem_write,
        "mem_width": dut.mem_width,
        "is_branch": dut.is_branch,
        "is_jal": dut.is_jal,
        "is_jalr": dut.is_jalr,
    }
    observed = {}
    for name in OUTPUT_PORTS:
        try:
            observed[name] = int(raw_ports[name].value)
        except ValueError as exc:
            raise AssertionError(
                f"{label} (opcode=0x{opcode:02X}, funct3=0x0, funct7=0x00): "
                f"output {name} is undefined (observed={raw_ports[name].value!r})"
            ) from exc
    return observed


def _assert_global_invariants(label, opcode, observed):
    ctrl_flow_sum = observed["is_branch"] + observed["is_jal"] + observed["is_jalr"]
    assert ctrl_flow_sum <= 1, (
        f"{label} (opcode=0x{opcode:02X}): at most one control-flow flag may be 1; "
        f"got is_branch={observed['is_branch']}, is_jal={observed['is_jal']}, "
        f"is_jalr={observed['is_jalr']}"
    )
    assert not (observed["reg_write"] == 1 and observed["mem_write"] == 1), (
        f"{label} (opcode=0x{opcode:02X}): reg_write and mem_write cannot both be 1; "
        f"got reg_write={observed['reg_write']}, mem_write={observed['mem_write']}"
    )
    assert observed["mem_width"] in (0x0, 0x1, 0x2), (
        f"{label} (opcode=0x{opcode:02X}): mem_width must avoid undefined encoding 0x3; "
        f"got mem_width=0x{observed['mem_width']:X}"
    )
    assert observed["imm_sel"] in (0x0, 0x1, 0x2, 0x3, 0x4), (
        f"{label} (opcode=0x{opcode:02X}): imm_sel must remain within 0x0..0x4; "
        f"got imm_sel=0x{observed['imm_sel']:X}"
    )


@cocotb.test()
async def test_control_unit_opcode_class_separation(dut):
    """Verify distinct eleven-port control signatures across all nine legal RV32I opcodes at funct3=0x0, funct7=0x00."""
    # Hold funct3 and funct7 fixed at their zero baseline throughout the test.
    dut.funct3.value = 0x0
    dut.funct7.value = 0x00

    seen_signatures = {}

    for label, opcode, expected in OPCODE_CLASS_BASELINE:
        dut.opcode.value = opcode
        await Timer(1, unit="ns")

        observed = _read_outputs(dut, label, opcode)
        _assert_global_invariants(label, opcode, observed)

        assert observed == expected, (
            f"{label} decode mismatch (opcode=0x{opcode:02X}, funct3=0x0, funct7=0x00): "
            f"expected {_format_outputs(expected)}; got {_format_outputs(observed)}"
        )

        signature = tuple(observed[name] for name in OUTPUT_PORTS)
        assert signature not in seen_signatures, (
            f"Opcode class aliasing detected between {seen_signatures[signature]} and "
            f"{label} (opcode=0x{opcode:02X}): shared signature {_format_outputs(observed)}"
        )
        seen_signatures[signature] = f"{label} (opcode=0x{opcode:02X})"

    assert len(seen_signatures) == 9, (
        f"Expected 9 distinct opcode-class control signatures; got {len(seen_signatures)}"
    )

    # Confirm closing combinational transition from OP (ADD) back to STORE (SB)
    # clears reg_write while asserting mem_write, imm_sel=0x1, and alu_src_b=1.
    closing_label, closing_opcode, closing_expected = OPCODE_CLASS_BASELINE[0]
    dut.opcode.value = closing_opcode
    await Timer(1, unit="ns")

    closing_observed = _read_outputs(dut, f"transition OP -> {closing_label}", closing_opcode)
    _assert_global_invariants(f"transition OP -> {closing_label}", closing_opcode, closing_observed)
    assert closing_observed == closing_expected, (
        f"Combinational transition OP (opcode=0x33) -> {closing_label} "
        f"(opcode=0x{closing_opcode:02X}) mismatch: "
        f"expected {_format_outputs(closing_expected)}; got {_format_outputs(closing_observed)}"
    )

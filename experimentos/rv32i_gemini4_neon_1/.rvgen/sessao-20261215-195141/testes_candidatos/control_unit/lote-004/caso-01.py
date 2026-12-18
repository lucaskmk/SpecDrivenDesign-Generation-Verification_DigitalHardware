import cocotb
from cocotb.triggers import Timer

LOAD_OPCODE = 0x03

# Representative 7-bit upper-immediate patterns on funct7 (imm[11:5]):
# zero (0x00), positive with bit 5 set (0x20), negative alternating (0x55),
# and negative all-ones (0x7F).
LOAD_FUNCT7_PATTERNS = (
    ("zero", 0x00),
    ("positive_bit5", 0x20),
    ("negative_alt", 0x55),
    ("negative_ones", 0x7F),
)

# Legal RV32I LOAD variants: (mnemonic, funct3, expected mem_width).
# Ordered so mem_width transitions across byte (0x0), halfword (0x1), and word (0x2).
LEGAL_LOAD_VARIANTS = (
    ("LB", 0x0, 0x0),
    ("LH", 0x1, 0x1),
    ("LW", 0x2, 0x2),
    ("LBU", 0x4, 0x0),
    ("LHU", 0x5, 0x1),
)

VALID_IMM_SELS = (0x0, 0x1, 0x2, 0x3, 0x4)


def _read_defined_int(signal, port_name: str, context: str) -> int:
    try:
        return int(signal.value)
    except ValueError as exc:
        raise AssertionError(
            f"{context}: output port '{port_name}' is not a defined binary value "
            f"(observed={signal.value!r})"
        ) from exc


def _sample_outputs(dut, context: str) -> dict[str, int]:
    return {
        "imm_sel": _read_defined_int(dut.imm_sel, "imm_sel", context),
        "alu_op": _read_defined_int(dut.alu_op, "alu_op", context),
        "alu_src_a": _read_defined_int(dut.alu_src_a, "alu_src_a", context),
        "alu_src_b": _read_defined_int(dut.alu_src_b, "alu_src_b", context),
        "reg_write": _read_defined_int(dut.reg_write, "reg_write", context),
        "wb_sel": _read_defined_int(dut.wb_sel, "wb_sel", context),
        "mem_write": _read_defined_int(dut.mem_write, "mem_write", context),
        "mem_width": _read_defined_int(dut.mem_width, "mem_width", context),
        "is_branch": _read_defined_int(dut.is_branch, "is_branch", context),
        "is_jal": _read_defined_int(dut.is_jal, "is_jal", context),
        "is_jalr": _read_defined_int(dut.is_jalr, "is_jalr", context),
    }


def _format_outputs(state: dict[str, int]) -> str:
    return (
        f"imm_sel=0x{state['imm_sel']:X}, alu_op=0x{state['alu_op']:X}, "
        f"alu_src_a={state['alu_src_a']}, alu_src_b={state['alu_src_b']}, "
        f"reg_write={state['reg_write']}, wb_sel=0x{state['wb_sel']:X}, "
        f"mem_write={state['mem_write']}, mem_width=0x{state['mem_width']:X}, "
        f"is_branch={state['is_branch']}, is_jal={state['is_jal']}, "
        f"is_jalr={state['is_jalr']}"
    )


def _assert_global_invariants(observed: dict[str, int], context: str) -> None:
    cf_count = observed["is_branch"] + observed["is_jal"] + observed["is_jalr"]
    assert cf_count <= 1, (
        f"{context}: global invariant violated: at most one control-flow flag may be 1; "
        f"expected sum <= 1, got is_branch={observed['is_branch']}, "
        f"is_jal={observed['is_jal']}, is_jalr={observed['is_jalr']}"
    )
    assert not (observed["mem_write"] == 1 and observed["reg_write"] == 1), (
        f"{context}: global invariant violated: mem_write and reg_write cannot both be 1; "
        f"got mem_write={observed['mem_write']}, reg_write={observed['reg_write']}"
    )
    assert observed["mem_width"] != 0x3, (
        f"{context}: global invariant violated: mem_width must never be undefined 0x3; "
        f"got mem_width=0x{observed['mem_width']:X}"
    )
    assert observed["imm_sel"] in VALID_IMM_SELS, (
        f"{context}: global invariant violated: imm_sel must be in 0x0..0x4; "
        f"got imm_sel=0x{observed['imm_sel']:X}"
    )


def _expected_load_outputs(mem_width: int) -> dict[str, int]:
    return {
        "imm_sel": 0x0,
        "alu_op": 0x0,
        "alu_src_a": 0,
        "alu_src_b": 1,
        "reg_write": 1,
        "wb_sel": 0x1,
        "mem_write": 0,
        "mem_width": mem_width,
        "is_branch": 0,
        "is_jal": 0,
        "is_jalr": 0,
    }


@cocotb.test()
async def test_control_unit_load_width_and_funct7_invariance(dut):
    """Verify RV32I LOAD mem_width decoding and funct7 invariance for LB, LBU, LH, LHU, and LW."""
    # Explicitly initialize all declared input ports before sampling.
    dut.opcode.value = LOAD_OPCODE
    dut.funct3.value = 0x0
    dut.funct7.value = 0x00
    await Timer(1, unit="ns")

    observed_widths_by_mnemonic: dict[str, int] = {}

    for mnemonic, funct3, expected_width in LEGAL_LOAD_VARIANTS:
        expected = _expected_load_outputs(expected_width)
        baseline_outputs = None

        for pattern_name, funct7 in LOAD_FUNCT7_PATTERNS:
            context = (
                f"{mnemonic} (opcode=0x{LOAD_OPCODE:02X}, funct3=0x{funct3:X}, "
                f"funct7=0x{funct7:02X} [{pattern_name}])"
            )

            dut.opcode.value = LOAD_OPCODE
            dut.funct3.value = funct3
            dut.funct7.value = funct7
            await Timer(1, unit="ns")

            observed = _sample_outputs(dut, context)
            _assert_global_invariants(observed, context)

            assert observed == expected, (
                f"{context} decode mismatch: "
                f"expected ({_format_outputs(expected)}); "
                f"got ({_format_outputs(observed)})"
            )

            if baseline_outputs is None:
                baseline_outputs = observed
            else:
                assert observed == baseline_outputs, (
                    f"{context} broke funct7 invariance relative to funct7=0x00: "
                    f"expected ({_format_outputs(baseline_outputs)}); "
                    f"got ({_format_outputs(observed)})"
                )

        observed_widths_by_mnemonic[mnemonic] = baseline_outputs["mem_width"]

    assert observed_widths_by_mnemonic["LB"] == observed_widths_by_mnemonic["LBU"] == 0x0, (
        "Byte load mem_width mismatch: expected LB=0x0 and LBU=0x0; "
        f"got LB=0x{observed_widths_by_mnemonic['LB']:X}, "
        f"LBU=0x{observed_widths_by_mnemonic['LBU']:X}"
    )
    assert observed_widths_by_mnemonic["LH"] == observed_widths_by_mnemonic["LHU"] == 0x1, (
        "Halfword load mem_width mismatch: expected LH=0x1 and LHU=0x1; "
        f"got LH=0x{observed_widths_by_mnemonic['LH']:X}, "
        f"LHU=0x{observed_widths_by_mnemonic['LHU']:X}"
    )
    assert observed_widths_by_mnemonic["LW"] == 0x2, (
        "Word load mem_width mismatch: expected LW=0x2; "
        f"got LW=0x{observed_widths_by_mnemonic['LW']:X}"
    )
    distinct_widths = set(observed_widths_by_mnemonic.values())
    assert distinct_widths == {0x0, 0x1, 0x2}, (
        "Expected distinct LOAD mem_width encodings {0x0, 0x1, 0x2}; "
        f"got {{{', '.join(f'0x{w:X}' for w in sorted(distinct_widths))}}}"
    )

import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


# Every one-bit output of the decoder, with the value expected for a legal
# OP-IMM (class I8) instruction whose destination register is not x0.
EXPECTED_FLAGS = {
    "illegal": 0,
    "rs1_int_used": 1,
    "rs2_int_used": 0,
    "rs1_fp_used": 0,
    "rs2_fp_used": 0,
    "rs3_fp_used": 0,
    "reg_write": 1,
    "fp_write": 0,
    "mem_read": 0,
    "mem_write": 0,
    "src_a_pc": 0,
    "src_b_imm": 1,
    "is_branch": 0,
    "is_jal": 0,
    "is_jalr": 0,
    "use_div": 0,
    "use_fpu_addmul": 0,
    "use_fpu_divsqrt": 0,
    "use_fpu_convcmp": 0,
    "is_csr": 0,
    "is_ecall": 0,
    "is_ebreak": 0,
    "is_mret": 0,
    "is_system_serial": 0,
}

RD_NUM = 5
RS1_NUM = 9
IMM_VALUE = 22  # low five bits non-zero, different from rd and rs1


def _read_bit(dut, name):
    """Read a one-bit output and require it to be a resolved 0 or 1."""
    text = str(getattr(dut, name).value)
    assert text in ("0", "1"), (
        f"{name} is not resolved: expected 0 or 1, observed {text!r}"
    )
    return int(text)


@cocotb.test()
async def test_decoder_op_imm_flag_vector(dut):
    """Legal ADDI with non-zero rd: immediate second operand, rs2 not read."""
    program = assemble_rv32imfcb_zicond_zicsr("addi x5, x9, 22")
    word = program[min(program)] & 0xFFFFFFFF

    # Baseline side inputs; purely combinational: drive, settle, sample.
    dut.instr.value = word
    dut.c_illegal.value = 0
    dut.fs_off.value = 0
    dut.frm.value = 0x0

    await Timer(1, unit="ns")

    # Supporting fact: the raw rs2 field carries the low immediate bits and is
    # non-zero, so rs2_int_used = 0 is not explained by an empty field.
    expected_rs2_field = IMM_VALUE & 0x1F
    assert expected_rs2_field != 0x0, (
        f"stimulus error: expected non-zero rs2 field, "
        f"got 0x{expected_rs2_field:02X}"
    )
    assert expected_rs2_field not in (RD_NUM, RS1_NUM), (
        f"stimulus error: rs2 field 0x{expected_rs2_field:02X} must differ "
        f"from rd 0x{RD_NUM:02X} and rs1 0x{RS1_NUM:02X}"
    )
    rs2_text = str(dut.rs2.value)
    assert all(ch in "01" for ch in rs2_text), (
        f"rs2 field is not resolved: expected only 0/1 bits, "
        f"observed {rs2_text!r}"
    )
    observed_rs2_field = int(dut.rs2.value)
    assert observed_rs2_field == expected_rs2_field, (
        f"rs2 field mismatch: expected 0x{expected_rs2_field:02X}, "
        f"observed 0x{observed_rs2_field:02X}"
    )

    # Sample every one-bit output; each must be a resolved 0 or 1.
    observed = {name: _read_bit(dut, name) for name in EXPECTED_FLAGS}

    # Focal checks: OP-IMM selects the immediate and reads only x[rs1].
    assert observed["illegal"] == 0, (
        f"illegal mismatch for legal ADDI: expected 0, "
        f"observed {observed['illegal']}"
    )
    assert observed["src_b_imm"] == 1, (
        f"src_b_imm mismatch for OP-IMM: expected 1, "
        f"observed {observed['src_b_imm']}"
    )
    assert observed["src_a_pc"] == 0, (
        f"src_a_pc mismatch for OP-IMM: expected 0, "
        f"observed {observed['src_a_pc']}"
    )
    assert observed["rs1_int_used"] == 1, (
        f"rs1_int_used mismatch for OP-IMM: expected 1, "
        f"observed {observed['rs1_int_used']}"
    )
    assert observed["rs2_int_used"] == 0, (
        f"rs2_int_used mismatch for OP-IMM with rs2 field "
        f"0x{observed_rs2_field:02X}: expected 0, "
        f"observed {observed['rs2_int_used']}"
    )
    assert observed["reg_write"] == 1, (
        f"reg_write mismatch for OP-IMM with rd 0x{RD_NUM:02X}: expected 1, "
        f"observed {observed['reg_write']}"
    )
    assert observed["fp_write"] == 0, (
        f"fp_write mismatch for OP-IMM: expected 0, "
        f"observed {observed['fp_write']}"
    )

    # Full one-bit flag vector for class I8.
    for name, expected in EXPECTED_FLAGS.items():
        assert observed[name] == expected, (
            f"{name} mismatch for OP-IMM (ADDI): expected {expected}, "
            f"observed {observed[name]}"
        )

    # Contract invariants on this vector.
    assert observed["reg_write"] + observed["fp_write"] <= 1, (
        f"invariant violated: expected reg_write and fp_write not both 1, "
        f"observed {observed['reg_write']} and {observed['fp_write']}"
    )
    assert observed["mem_read"] + observed["mem_write"] <= 1, (
        f"invariant violated: expected mem_read and mem_write not both 1, "
        f"observed {observed['mem_read']} and {observed['mem_write']}"
    )
    assert observed["rs1_int_used"] + observed["rs1_fp_used"] <= 1, (
        f"invariant violated: expected rs1 int/fp not both 1, "
        f"observed {observed['rs1_int_used']} and {observed['rs1_fp_used']}"
    )
    assert observed["rs2_int_used"] + observed["rs2_fp_used"] <= 1, (
        f"invariant violated: expected rs2 int/fp not both 1, "
        f"observed {observed['rs2_int_used']} and {observed['rs2_fp_used']}"
    )
    unit_flags = (
        "use_div", "use_fpu_addmul", "use_fpu_divsqrt", "use_fpu_convcmp",
    )
    unit_count = sum(observed[name] for name in unit_flags)
    assert unit_count <= 1, (
        f"invariant violated: expected at most 1 unit-select flag, "
        f"observed {unit_count}"
    )
    ctrl_flags = (
        "is_branch", "is_jal", "is_jalr", "is_csr",
        "is_ecall", "is_ebreak", "is_mret",
    )
    ctrl_count = sum(observed[name] for name in ctrl_flags)
    assert ctrl_count <= 1, (
        f"invariant violated: expected at most 1 control-transfer/system "
        f"flag, observed {ctrl_count}"
    )

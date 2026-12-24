import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


# One-bit control outputs expected for a legal class I9 (OP) instruction
# with a non-zero destination register.
EXPECTED_FLAGS = {
    "illegal": 0,
    "rs1_int_used": 1,
    "rs2_int_used": 1,
    "reg_write": 1,
    "rs1_fp_used": 0,
    "rs2_fp_used": 0,
    "rs3_fp_used": 0,
    "fp_write": 0,
    "mem_read": 0,
    "mem_write": 0,
    "src_a_pc": 0,
    "src_b_imm": 0,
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


def read_bit(dut, name):
    """Read a scalar std_logic output, requiring a resolved 0/1 value."""
    value = getattr(dut, name).value
    assert value.is_resolvable, (
        f"{name} is not a resolved logic level: expected 0 or 1, observed {value}"
    )
    return int(value)


@cocotb.test()
async def test_decoder_op_class_flag_vector(dut):
    """Legal ADD (class I9, OP group) with non-zero rd: one-bit flag vector matches the class row."""
    program = assemble_rv32imfcb_zicond_zicsr("add x5, x9, x22")
    word = program[0] & 0xFFFFFFFF

    # Baseline side inputs: no compressed-illegal, FP state enabled, frm = RNE.
    dut.instr.value = word
    dut.c_illegal.value = 0
    dut.frm.value = 0x0
    dut.fs_off.value = 0

    await Timer(1, unit="ns")

    observed = {name: read_bit(dut, name) for name in EXPECTED_FLAGS}

    # Class row comparison for every one-bit output.
    for name, expected in EXPECTED_FLAGS.items():
        assert observed[name] == expected, (
            f"{name} mismatch for ADD x5,x9,x22 (instr=0x{word:08X}): "
            f"expected {expected}, observed {observed[name]}"
        )

    # Contract invariants on this vector.
    assert not (observed["reg_write"] and observed["fp_write"]), (
        f"invariant violated: expected reg_write and fp_write not both 1, "
        f"observed reg_write={observed['reg_write']} fp_write={observed['fp_write']}"
    )
    assert not (observed["mem_read"] and observed["mem_write"]), (
        f"invariant violated: expected mem_read and mem_write not both 1, "
        f"observed mem_read={observed['mem_read']} mem_write={observed['mem_write']}"
    )
    assert not (observed["rs1_int_used"] and observed["rs1_fp_used"]), (
        f"invariant violated: expected rs1_int_used and rs1_fp_used not both 1, "
        f"observed rs1_int_used={observed['rs1_int_used']} "
        f"rs1_fp_used={observed['rs1_fp_used']}"
    )
    assert not (observed["rs2_int_used"] and observed["rs2_fp_used"]), (
        f"invariant violated: expected rs2_int_used and rs2_fp_used not both 1, "
        f"observed rs2_int_used={observed['rs2_int_used']} "
        f"rs2_fp_used={observed['rs2_fp_used']}"
    )

    unit_flags = ("use_div", "use_fpu_addmul", "use_fpu_divsqrt", "use_fpu_convcmp")
    unit_count = sum(observed[name] for name in unit_flags)
    assert unit_count <= 1, (
        f"invariant violated: expected at most 1 unit-select flag set, "
        f"observed {unit_count} among {unit_flags}"
    )

    transfer_flags = (
        "is_branch",
        "is_jal",
        "is_jalr",
        "is_csr",
        "is_ecall",
        "is_ebreak",
        "is_mret",
    )
    transfer_count = sum(observed[name] for name in transfer_flags)
    assert transfer_count <= 1, (
        f"invariant violated: expected at most 1 control-transfer/system flag set, "
        f"observed {transfer_count} among {transfer_flags}"
    )

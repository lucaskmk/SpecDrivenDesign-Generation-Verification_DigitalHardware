import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


SRC_RS1 = 9
SRC_RS2 = 22

# One-bit flags expected for class I9 (OP) with rd = x0.
EXPECTED_FLAGS = {
    "reg_write": 0,
    "illegal": 0,
    "rs1_int_used": 1,
    "rs2_int_used": 1,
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


def _resolved_int(dut, name):
    """Read a public output, requiring every bit to be a resolved 0 or 1."""
    value = getattr(dut, name).value
    text = str(value)
    assert len(text) > 0 and all(ch in "01" for ch in text), (
        f"{name} is not resolved: expected only 0/1 bits, observed '{text}'"
    )
    return int(value)


@cocotb.test()
async def test_decoder_op_add_rd_x0_suppresses_reg_write(dut):
    """Legal ADD with rd = x0: reg_write is 0, other class I9 flags unchanged."""
    program = assemble_rv32imfcb_zicond_zicsr("add x0, x9, x22")
    assert len(program) == 1, (
        f"assembler output: expected 1 instruction, observed {len(program)}"
    )
    word = int(program[min(program)])

    # Baseline side inputs: no upstream illegal, FS enabled, frm = RNE.
    dut.instr.value = word
    dut.c_illegal.value = 0
    dut.frm.value = 0
    dut.fs_off.value = 0

    await Timer(1, unit="ns")

    # Focal observation: destination x0 suppresses reg_write.
    reg_write = _resolved_int(dut, "reg_write")
    assert reg_write == 0, (
        f"reg_write for ADD x0,x9,x22 (instr 0x{word:08X}): "
        f"expected 0, observed {reg_write}"
    )

    rd = _resolved_int(dut, "rd")
    assert rd == 0, f"rd field: expected 0x00, observed 0x{rd:02X}"

    rs1 = _resolved_int(dut, "rs1")
    assert rs1 == SRC_RS1, (
        f"rs1 field: expected 0x{SRC_RS1:02X}, observed 0x{rs1:02X}"
    )

    rs2 = _resolved_int(dut, "rs2")
    assert rs2 == SRC_RS2, (
        f"rs2 field: expected 0x{SRC_RS2:02X}, observed 0x{rs2:02X}"
    )

    # Every one-bit flag must be resolved and match the class I9 row with rd = x0.
    for name, expected in EXPECTED_FLAGS.items():
        observed = _resolved_int(dut, name)
        assert observed == expected, (
            f"{name} for ADD x0,x9,x22 (instr 0x{word:08X}): "
            f"expected {expected}, observed {observed}"
        )

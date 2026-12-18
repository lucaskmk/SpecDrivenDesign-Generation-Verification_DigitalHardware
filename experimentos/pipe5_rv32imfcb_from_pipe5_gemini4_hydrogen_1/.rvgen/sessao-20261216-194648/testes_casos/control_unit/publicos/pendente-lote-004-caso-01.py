import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _check_fence_nop_outputs(dut, instr_word: int) -> None:
    """Assert all 29 control_unit outputs match the safe FENCE NOP defaults."""
    vector_ports = (
        ("alu_op", dut.alu_op, 0x00, 2),
        ("alu_src_b", dut.alu_src_b, 0x0, 1),
        ("wb_sel", dut.wb_sel, 0x0, 1),
        ("data_width", dut.data_width, 0x0, 1),
        ("branch_op", dut.branch_op, 0x0, 1),
        ("fpu_unit_sel", dut.fpu_unit_sel, 0x0, 1),
        ("fpu_op", dut.fpu_op, 0x0, 1),
        ("csr_op", dut.csr_op, 0x0, 1),
    )
    for name, port, expected, hex_width in vector_ports:
        observed = int(port.value)
        assert observed == expected, (
            f"FENCE NOP (instr=0x{instr_word:08X}): expected {name}=0x{expected:0{hex_width}X}, "
            f"got 0x{observed:0{hex_width}X}"
        )

    scalar_ports = (
        ("alu_src_a", dut.alu_src_a),
        ("reg_write", dut.reg_write),
        ("data_write", dut.data_write),
        ("load_unsigned", dut.load_unsigned),
        ("is_branch", dut.is_branch),
        ("is_jal", dut.is_jal),
        ("is_jalr", dut.is_jalr),
        ("fp_reg_write", dut.fp_reg_write),
        ("is_fp", dut.is_fp),
        ("fp_uses_rm", dut.fp_uses_rm),
        ("fp_sets_flags", dut.fp_sets_flags),
        ("uses_rs1", dut.uses_rs1),
        ("uses_rs2", dut.uses_rs2),
        ("uses_fs1", dut.uses_fs1),
        ("uses_fs2", dut.uses_fs2),
        ("uses_fs3", dut.uses_fs3),
        ("is_csr", dut.is_csr),
        ("is_ecall", dut.is_ecall),
        ("is_ebreak", dut.is_ebreak),
        ("is_mret", dut.is_mret),
        ("is_illegal", dut.is_illegal),
    )
    for name, port in scalar_ports:
        observed = int(port.value)
        assert observed == 0, (
            f"FENCE NOP (instr=0x{instr_word:08X}): expected {name}=0, got {observed}"
        )


@cocotb.test()
async def test_control_unit_fence_nop(dut):
    """Verify FENCE instructions decode as legal NOPs with safe default outputs across all 29 ports."""
    _ = assemble_rv32imfcb_zicond_zicsr(
        "fence iorw, iorw\n"
        "fence rw, rw\n"
        "fence r, w\n"
        "fence i, o\n"
        "fence w, r"
    )

    fence_words = (
        0x0FF0000F,
        0x0330000F,
        0x0210000F,
        0x0840000F,
        0x0120000F,
    )

    for instr_word in fence_words:
        dut.instr.value = instr_word & 0xFFFFFFFF
        await Timer(1, unit="ns")
        _check_fence_nop_outputs(dut, instr_word)

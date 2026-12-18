import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_control_unit_conditional_branches(dut):
    """Verify combinational decode of all six RV32I conditional branch instructions."""
    program = assemble_rv32imcb_zicond_zicsr(
        "target_bwd: beq x5, x6, target_fwd\n"
        "bne x7, x8, target_fwd\n"
        "blt x9, x10, target_fwd\n"
        "bge x11, x12, target_fwd\n"
        "bltu x13, x14, target_fwd\n"
        "target_fwd: bgeu x15, x16, target_bwd"
    )

    branch_cases = [
        ("BEQ", 0x0, program[0x00]),
        ("BNE", 0x1, program[0x04]),
        ("BLT", 0x4, program[0x08]),
        ("BGE", 0x5, program[0x0C]),
        ("BLTU", 0x6, program[0x10]),
        ("BGEU", 0x7, program[0x14]),
    ]

    for mnemonic, expected_branch_op, instr_word in branch_cases:
        dut.instr.value = instr_word
        await Timer(1, unit="ns")

        alu_op = int(dut.alu_op.value)
        alu_src_a = int(dut.alu_src_a.value)
        alu_src_b = int(dut.alu_src_b.value)
        reg_write = int(dut.reg_write.value)
        wb_sel = int(dut.wb_sel.value)
        data_write = int(dut.data_write.value)
        data_width = int(dut.data_width.value)
        load_unsigned = int(dut.load_unsigned.value)
        branch_op = int(dut.branch_op.value)
        is_branch = int(dut.is_branch.value)
        is_jal = int(dut.is_jal.value)
        is_jalr = int(dut.is_jalr.value)
        is_load = int(dut.is_load.value)
        is_csr = int(dut.is_csr.value)
        csr_op = int(dut.csr_op.value)
        is_ecall = int(dut.is_ecall.value)
        is_ebreak = int(dut.is_ebreak.value)
        is_mret = int(dut.is_mret.value)
        is_illegal = int(dut.is_illegal.value)

        assert alu_op == 0x00, f"{mnemonic}: expected alu_op 0x00, got 0x{alu_op:02X}"
        assert alu_src_a == 0, f"{mnemonic}: expected alu_src_a 0, got {alu_src_a}"
        assert alu_src_b == 0x0, f"{mnemonic}: expected alu_src_b 0x0, got 0x{alu_src_b:X}"
        assert reg_write == 0, f"{mnemonic}: expected reg_write 0, got {reg_write}"
        assert wb_sel == 0x0, f"{mnemonic}: expected wb_sel 0x0, got 0x{wb_sel:X}"
        assert data_write == 0, f"{mnemonic}: expected data_write 0, got {data_write}"
        assert data_width == 0x0, f"{mnemonic}: expected data_width 0x0, got 0x{data_width:X}"
        assert load_unsigned == 0, f"{mnemonic}: expected load_unsigned 0, got {load_unsigned}"
        assert branch_op == expected_branch_op, (
            f"{mnemonic}: expected branch_op 0x{expected_branch_op:X}, got 0x{branch_op:X}"
        )
        assert is_branch == 1, f"{mnemonic}: expected is_branch 1, got {is_branch}"
        assert is_jal == 0, f"{mnemonic}: expected is_jal 0, got {is_jal}"
        assert is_jalr == 0, f"{mnemonic}: expected is_jalr 0, got {is_jalr}"
        assert is_load == 0, f"{mnemonic}: expected is_load 0, got {is_load}"
        assert is_csr == 0, f"{mnemonic}: expected is_csr 0, got {is_csr}"
        assert csr_op == 0x0, f"{mnemonic}: expected csr_op 0x0, got 0x{csr_op:X}"
        assert is_ecall == 0, f"{mnemonic}: expected is_ecall 0, got {is_ecall}"
        assert is_ebreak == 0, f"{mnemonic}: expected is_ebreak 0, got {is_ebreak}"
        assert is_mret == 0, f"{mnemonic}: expected is_mret 0, got {is_mret}"
        assert is_illegal == 0, f"{mnemonic}: expected is_illegal 0, got {is_illegal}"

import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_control_unit_op_funct7_decoding(dut):
    """Verify combinational decoding of all 37 OP-class instructions across RV32I, M, Zba, Zbb, Zbs, and Zicond."""
    program = assemble_rv32imb_zicond(
        """
        add x5, x10, x19
        sub x5, x10, x19
        sll x5, x10, x19
        slt x5, x10, x19
        sltu x5, x10, x19
        xor x5, x10, x19
        srl x5, x10, x19
        sra x5, x10, x19
        or x5, x10, x19
        and x5, x10, x19
        mul x5, x10, x19
        mulh x5, x10, x19
        mulhsu x5, x10, x19
        mulhu x5, x10, x19
        div x5, x10, x19
        divu x5, x10, x19
        rem x5, x10, x19
        remu x5, x10, x19
        sh1add x5, x10, x19
        sh2add x5, x10, x19
        sh3add x5, x10, x19
        andn x5, x10, x19
        orn x5, x10, x19
        xnor x5, x10, x19
        min x5, x10, x19
        minu x5, x10, x19
        max x5, x10, x19
        maxu x5, x10, x19
        zext.h x5, x10
        rol x5, x10, x19
        ror x5, x10, x19
        bclr x5, x10, x19
        bext x5, x10, x19
        binv x5, x10, x19
        bset x5, x10, x19
        czero.eqz x5, x10, x19
        czero.nez x5, x10, x19
        """
    )

    expected_ops = [
        ("add", 0x00),
        ("sub", 0x01),
        ("sll", 0x02),
        ("slt", 0x03),
        ("sltu", 0x04),
        ("xor", 0x05),
        ("srl", 0x06),
        ("sra", 0x07),
        ("or", 0x08),
        ("and", 0x09),
        ("mul", 0x0B),
        ("mulh", 0x0C),
        ("mulhsu", 0x0D),
        ("mulhu", 0x0E),
        ("div", 0x0F),
        ("divu", 0x10),
        ("rem", 0x11),
        ("remu", 0x12),
        ("sh1add", 0x13),
        ("sh2add", 0x14),
        ("sh3add", 0x15),
        ("andn", 0x16),
        ("orn", 0x17),
        ("xnor", 0x18),
        ("min", 0x19),
        ("minu", 0x1A),
        ("max", 0x1B),
        ("maxu", 0x1C),
        ("zext.h", 0x1D),
        ("rol", 0x1E),
        ("ror", 0x1F),
        ("bclr", 0x27),
        ("bext", 0x28),
        ("binv", 0x29),
        ("bset", 0x2A),
        ("czero.eqz", 0x2B),
        ("czero.nez", 0x2C),
    ]

    for index, (mnemonic, expected_alu_op) in enumerate(expected_ops):
        instr_word = program[index * 4]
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

        assert alu_op == expected_alu_op, (
            f"{mnemonic} (0x{instr_word:08X}): expected alu_op=0x{expected_alu_op:02X}, "
            f"got 0x{alu_op:02X}"
        )
        assert alu_src_a == 0, (
            f"{mnemonic} (0x{instr_word:08X}): expected alu_src_a=0, got {alu_src_a}"
        )
        assert alu_src_b == 0x0, (
            f"{mnemonic} (0x{instr_word:08X}): expected alu_src_b=0x0, got 0x{alu_src_b:X}"
        )
        assert reg_write == 1, (
            f"{mnemonic} (0x{instr_word:08X}): expected reg_write=1, got {reg_write}"
        )
        assert wb_sel == 0x0, (
            f"{mnemonic} (0x{instr_word:08X}): expected wb_sel=0x0, got 0x{wb_sel:X}"
        )
        assert data_write == 0, (
            f"{mnemonic} (0x{instr_word:08X}): expected data_write=0, got {data_write}"
        )
        assert data_width == 0x0, (
            f"{mnemonic} (0x{instr_word:08X}): expected data_width=0x0, got 0x{data_width:X}"
        )
        assert load_unsigned == 0, (
            f"{mnemonic} (0x{instr_word:08X}): expected load_unsigned=0, got {load_unsigned}"
        )
        assert branch_op == 0x0, (
            f"{mnemonic} (0x{instr_word:08X}): expected branch_op=0x0, got 0x{branch_op:X}"
        )
        assert is_branch == 0, (
            f"{mnemonic} (0x{instr_word:08X}): expected is_branch=0, got {is_branch}"
        )
        assert is_jal == 0, (
            f"{mnemonic} (0x{instr_word:08X}): expected is_jal=0, got {is_jal}"
        )
        assert is_jalr == 0, (
            f"{mnemonic} (0x{instr_word:08X}): expected is_jalr=0, got {is_jalr}"
        )

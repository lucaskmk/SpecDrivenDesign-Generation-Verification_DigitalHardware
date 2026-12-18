import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_control_unit_zicsr_decoding(dut):
    """Verify combinational decoding of all six Zicsr instructions across RW/RO CSRs and zero operands."""
    program = assemble_rv32imcb_zicond_zicsr(
        """
        csrrw x5, mscratch, x10
        csrrs x6, mtvec, x11
        csrrc x7, mstatus, x12
        csrrwi x8, mscratch, 15
        csrrsi x9, mepc, 4
        csrrci x10, mcause, 31
        csrrs x11, mhartid, x0
        csrrw x0, cycle, x13
        csrrc x0, instret, x0
        csrrwi x0, mhartid, 0
        csrrsi x12, cycle, 0
        csrrci x0, mscratch, 0
        """
    )

    expected_cases = [
        ("csrrw x5, mscratch, x10", 0x1),
        ("csrrs x6, mtvec, x11", 0x2),
        ("csrrc x7, mstatus, x12", 0x3),
        ("csrrwi x8, mscratch, 15", 0x5),
        ("csrrsi x9, mepc, 4", 0x6),
        ("csrrci x10, mcause, 31", 0x7),
        ("csrrs x11, mhartid, x0", 0x2),
        ("csrrw x0, cycle, x13", 0x1),
        ("csrrc x0, instret, x0", 0x3),
        ("csrrwi x0, mhartid, 0", 0x5),
        ("csrrsi x12, cycle, 0", 0x6),
        ("csrrci x0, mscratch, 0", 0x7),
    ]

    pcs = []
    pc = 0
    while pc in program:
        pcs.append(pc)
        word = program[pc] & 0xFFFFFFFF
        pc += 2 if (word & 0x3) != 0x3 else 4

    assert len(pcs) == len(expected_cases), (
        f"Expected {len(expected_cases)} instructions, got {len(pcs)}"
    )

    for pc, (asm_label, expected_csr_op) in zip(pcs, expected_cases):
        dut.instr.value = program[pc] & 0xFFFFFFFF
        await Timer(1, unit="ns")

        alu_op = int(dut.alu_op.value)
        assert alu_op == 0x00, f"[{asm_label}] Expected alu_op 0x00, got 0x{alu_op:02X}"

        alu_src_a = int(dut.alu_src_a.value)
        assert alu_src_a == 0, f"[{asm_label}] Expected alu_src_a 0, got {alu_src_a}"

        alu_src_b = int(dut.alu_src_b.value)
        assert alu_src_b == 0x0, f"[{asm_label}] Expected alu_src_b 0x0, got 0x{alu_src_b:X}"

        reg_write = int(dut.reg_write.value)
        assert reg_write == 1, f"[{asm_label}] Expected reg_write 1, got {reg_write}"

        wb_sel = int(dut.wb_sel.value)
        assert wb_sel == 0x3, f"[{asm_label}] Expected wb_sel 0x3, got 0x{wb_sel:X}"

        data_write = int(dut.data_write.value)
        assert data_write == 0, f"[{asm_label}] Expected data_write 0, got {data_write}"

        data_width = int(dut.data_width.value)
        assert data_width == 0x0, f"[{asm_label}] Expected data_width 0x0, got 0x{data_width:X}"

        load_unsigned = int(dut.load_unsigned.value)
        assert load_unsigned == 0, f"[{asm_label}] Expected load_unsigned 0, got {load_unsigned}"

        branch_op = int(dut.branch_op.value)
        assert branch_op == 0x0, f"[{asm_label}] Expected branch_op 0x0, got 0x{branch_op:X}"

        is_branch = int(dut.is_branch.value)
        assert is_branch == 0, f"[{asm_label}] Expected is_branch 0, got {is_branch}"

        is_jal = int(dut.is_jal.value)
        assert is_jal == 0, f"[{asm_label}] Expected is_jal 0, got {is_jal}"

        is_jalr = int(dut.is_jalr.value)
        assert is_jalr == 0, f"[{asm_label}] Expected is_jalr 0, got {is_jalr}"

        is_load = int(dut.is_load.value)
        assert is_load == 0, f"[{asm_label}] Expected is_load 0, got {is_load}"

        is_csr = int(dut.is_csr.value)
        assert is_csr == 1, f"[{asm_label}] Expected is_csr 1, got {is_csr}"

        csr_op = int(dut.csr_op.value)
        assert csr_op == expected_csr_op, (
            f"[{asm_label}] Expected csr_op 0x{expected_csr_op:X}, got 0x{csr_op:X}"
        )

        is_ecall = int(dut.is_ecall.value)
        assert is_ecall == 0, f"[{asm_label}] Expected is_ecall 0, got {is_ecall}"

        is_ebreak = int(dut.is_ebreak.value)
        assert is_ebreak == 0, f"[{asm_label}] Expected is_ebreak 0, got {is_ebreak}"

        is_mret = int(dut.is_mret.value)
        assert is_mret == 0, f"[{asm_label}] Expected is_mret 0, got {is_mret}"

        is_illegal = int(dut.is_illegal.value)
        assert is_illegal == 0, f"[{asm_label}] Expected is_illegal 0, got {is_illegal}"

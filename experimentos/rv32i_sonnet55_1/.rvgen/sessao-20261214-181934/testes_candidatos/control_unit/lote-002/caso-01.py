import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_control_unit_op_imm_selects_immediate_operand_b(dut):
    """Plain ADDI with a small positive immediate selects the immediate as ALU operand B."""
    # Legal canonical non-shift OP-IMM word, small positive immediate (bit 10 clear),
    # non-zero rd and ordinary non-zero source register.
    program = assemble_rv32i("addi x5, x6, 12")
    assert len(program) == 1, f"expected a single assembled instruction, got {len(program)}"
    word = next(iter(program.values()))

    # Drive a known input and let the combinational logic settle.
    dut.instr.value = word
    await Timer(1, unit="ns")

    def check(name, signal, expected):
        observed = int(signal.value)
        assert observed == expected, (
            f"{name} for instr 0x{word:08X} (ADDI): expected 0x{expected:X}, "
            f"observed 0x{observed:X}"
        )

    # Newly covered fact: operand B is the immediate.
    check("alu_src_b_imm", dut.alu_src_b_imm, 1)

    # Baseline outputs, unchanged relative to the OP-class case.
    check("reg_write", dut.reg_write, 1)
    check("alu_src_a_pc", dut.alu_src_a_pc, 0)
    check("result_sel", dut.result_sel, 0x0)
    check("mem_write", dut.mem_write, 0)
    check("mem_read", dut.mem_read, 0)
    check("is_jal", dut.is_jal, 0)
    check("is_jalr", dut.is_jalr, 0)
    check("is_branch", dut.is_branch, 0)
    check("alu_op", dut.alu_op, 0x0)
    check("data_width", dut.data_width, 0x0)

import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_control_unit_store_word_mem_write(dut):
    """A canonical SW asserts mem_write and routes rs1 + S-imm through the ALU ADD."""
    # Legal source: store word, small positive offset, non-zero base and data registers.
    program = assemble_rv32i("sw x5, 8(x6)\n")
    assert len(program) == 1, f"expected one assembled instruction, got {len(program)}"
    word = next(iter(program.values()))

    # Drive a known value on the only input, then the store word.
    dut.instr.value = word
    await Timer(1, unit="ns")

    def check(name, signal, expected):
        observed = int(signal.value)
        assert observed == expected, (
            f"{name} for assembled SW word 0x{word:08X}: "
            f"expected 0x{expected:X}, observed 0x{observed:X}"
        )

    check("mem_write", dut.mem_write, 1)
    check("reg_write", dut.reg_write, 0)
    check("mem_read", dut.mem_read, 0)
    check("alu_src_a_pc", dut.alu_src_a_pc, 0)
    check("alu_src_b_imm", dut.alu_src_b_imm, 1)
    check("alu_op", dut.alu_op, 0x0)
    check("result_sel", dut.result_sel, 0x0)
    check("is_jal", dut.is_jal, 0)
    check("is_jalr", dut.is_jalr, 0)
    check("is_branch", dut.is_branch, 0)

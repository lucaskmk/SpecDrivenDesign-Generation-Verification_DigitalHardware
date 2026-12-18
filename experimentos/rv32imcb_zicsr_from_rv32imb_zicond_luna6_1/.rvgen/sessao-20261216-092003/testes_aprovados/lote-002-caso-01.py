import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_nonmemory_instruction_uses_word_width(dut):
    program = assemble_rv32imcb_zicond_zicsr("addi x1, x0, 1")

    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    dut.rst.value = 1
    await Timer(1, unit="ns")

    dut.instr_data.value = program[int(dut.instr_addr.value)]
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.data_width.value)
    assert observed == 0x2, (
        f"expected data_width=0x2 for a non-memory instruction, "
        f"observed 0x{observed:X}"
    )

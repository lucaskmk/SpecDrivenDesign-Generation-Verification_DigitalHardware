import cocotb
import cocotb.triggers
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def store_asserts_mem_write(dut):
    program = assemble_rv32i("sw x14, 4(x10)")
    pc, instr_word = next(iter(program.items()))
    instr_word = int(instr_word) & ((1 << 32) - 1)

    dut.instr.value = instr_word
    await cocotb.triggers.Timer(1, unit="ns")

    assert int(dut.mem_write.value) == 1, (
        f"mem_write expected 1 for a legal RV32I store, got {dut.mem_write.value}"
    )

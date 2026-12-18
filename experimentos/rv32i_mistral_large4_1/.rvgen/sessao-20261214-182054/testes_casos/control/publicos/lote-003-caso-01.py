import cocotb
import cocotb.triggers
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def load_instruction_asserts_load_en(dut):
    # Assemble one legal RV32I word-load instruction from source.
    program = assemble_rv32i("lw x5, 0(x6)")
    instr_word = int(next(iter(program.values())))

    # Drive the only input port and let the combinational decode settle.
    dut.instr.value = instr_word
    await cocotb.triggers.Timer(1, unit="ns")

    # Public-port witness: a LOAD instruction must assert load_en.
    assert int(dut.load_en.value) == 1, (
        f"load_en expected 1 for lw, got {int(dut.load_en.value)}"
    )

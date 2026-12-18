import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def auipc_pc_to_alu_a(dut):
    # Legal AUIPC with a distinguishable non-zero rd and a U immediate with many upper bits set.
    program = assemble_rv32i("auipc x21, 0x7ABCD")
    instr_word = next(iter(program.values())) & 0xFFFFFFFF

    # Drive the only input port and let the combinational decode settle.
    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    # AUIPC must select the current PC as ALU operand A.
    assert int(dut.alu_a_src.value) == 1, (
        f"alu_a_src expected 1 for AUIPC, got {dut.alu_a_src.value}"
    )

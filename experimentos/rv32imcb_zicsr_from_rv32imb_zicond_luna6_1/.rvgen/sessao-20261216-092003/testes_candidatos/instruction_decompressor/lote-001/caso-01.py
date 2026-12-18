import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_compressed_nop_expansion(dut):
    program = assemble_rv32imcb_zicond_zicsr("c.nop")
    dut.instr_data.value = program[0]
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (0x00000013, 1, 0)
    assert observed == expected, (
        f"Expected C.NOP expansion {expected}, observed {observed}"
    )

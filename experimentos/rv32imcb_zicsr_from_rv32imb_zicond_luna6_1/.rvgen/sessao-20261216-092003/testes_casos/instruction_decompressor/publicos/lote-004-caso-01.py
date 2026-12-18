import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_c_ebreak_expansion(dut):
    program = assemble_rv32imcb_zicond_zicsr("c.ebreak")
    dut.instr_data.value = program[0]
    await Timer(1, unit="ns")

    assert int(dut.instr.value) == 0x00100073, (
        f"Expected instr=0x00100073, observed 0x{int(dut.instr.value):08X}"
    )
    assert int(dut.is_compressed.value) == 1, (
        f"Expected is_compressed=0x1, observed 0x{int(dut.is_compressed.value):X}"
    )
    assert int(dut.illegal.value) == 0, (
        f"Expected illegal=0x0, observed 0x{int(dut.illegal.value):X}"
    )

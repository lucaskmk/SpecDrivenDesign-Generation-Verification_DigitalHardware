import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_i_immediate_all_ones(dut):
    program = assemble_rv32i("addi x1, x0, -1\n")
    dut.instr.value = program[0]
    await Timer(1, unit="ns")

    expected = 0xFFFFFFFF
    observed = int(dut.imm_i.value)
    assert observed == expected, (
        f"expected imm_i 0x{expected:08X}, observed 0x{observed:08X}"
    )

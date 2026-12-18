import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_i_immediate_low_bit_routing(dut):
    program = assemble_rv32i("addi x0, x0, 1")
    dut.instr.value = program[0]
    await Timer(1, unit="ns")

    observed = int(dut.imm_i.value)
    assert observed == 0x00000001, (
        f"expected imm_i 0x00000001, observed 0x{observed:08X}"
    )

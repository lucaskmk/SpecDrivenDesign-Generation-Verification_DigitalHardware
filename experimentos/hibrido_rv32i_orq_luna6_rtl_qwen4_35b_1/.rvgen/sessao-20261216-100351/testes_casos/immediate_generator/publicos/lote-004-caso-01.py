import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_s_immediate_low_bit_routing(dut):
    program = assemble_rv32i("sb x0, 1(x0)")
    dut.instr.value = program[0]
    await Timer(1, unit="ns")

    observed = int(dut.imm_s.value)
    expected = 0x00000001
    assert observed == expected, (
        f"expected imm_s 0x{expected:08X}, observed 0x{observed:08X}"
    )

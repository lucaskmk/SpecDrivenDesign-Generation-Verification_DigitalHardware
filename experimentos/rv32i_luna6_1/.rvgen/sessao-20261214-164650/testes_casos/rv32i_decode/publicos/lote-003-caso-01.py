import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_lui_selects_u_type_immediate_writeback(dut):
    program = assemble_rv32i("lui x1, 0x12345")
    dut.instr.value = program[0]
    await Timer(1, unit="ns")

    observed = int(dut.wb_sel.value)
    assert observed == 0x3, f"Expected wb_sel 0x3, observed 0x{observed:X}"

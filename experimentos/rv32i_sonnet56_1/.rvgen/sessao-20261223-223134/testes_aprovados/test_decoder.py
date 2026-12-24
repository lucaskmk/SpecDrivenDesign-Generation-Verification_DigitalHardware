import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_addi_immediate(dut):
    """addi x1, x0, -1 must produce a sign-extended I immediate."""
    dut.instr.value = 0xFFF00093
    await Timer(1, unit="ns")

    observed = int(dut.imm.value)
    assert observed == 0xFFFFFFFF, (
        f"instr=0xFFF00093 output imm: expected 0xFFFFFFFF, observed 0x{observed:08X}"
    )

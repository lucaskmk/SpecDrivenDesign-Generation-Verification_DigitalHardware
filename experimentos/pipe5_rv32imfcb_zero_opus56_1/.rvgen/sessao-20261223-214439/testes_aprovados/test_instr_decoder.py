import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_addi_immediate(dut):
    """ADDI x10, x10, 1 must produce the sign-extended I immediate 0x00000001."""
    dut.instr.value = 0x00150513
    dut.illegal_c.value = 0
    dut.frm.value = 0x0
    dut.fs.value = 0x1

    await Timer(1, unit="ns")

    expected = 0x00000001
    observed = dut.imm.value
    assert observed == expected, (
        f"ADDI instr=0x00150513: expected imm=0x{expected:08X}, observed imm={observed}"
    )

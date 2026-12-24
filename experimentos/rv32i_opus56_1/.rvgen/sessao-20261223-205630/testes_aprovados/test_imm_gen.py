import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_gen_i_type_smoke(dut):
    """Smoke test: the I-format immediate is sign-extended to 32 bits."""
    instr = 0xFEDCBA98
    imm_sel = 0x0
    expected = 0xFFFFFFED

    dut.instr.value = instr
    dut.imm_sel.value = imm_sel
    await Timer(1, unit="ns")

    actual = int(dut.imm.value)
    assert actual == expected, (
        f"imm_sel=0x{imm_sel:X} instr=0x{instr:08X}: "
        f"expected imm=0x{expected:08X}, got imm=0x{actual:08X}"
    )

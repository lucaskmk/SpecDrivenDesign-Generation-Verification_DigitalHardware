import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_gen_i_type_smoke(dut):
    """Smoke test for combinational I-type immediate extraction and sign extension."""
    dut.instr.value = 0xDA39C6D7
    dut.imm_sel.value = 0x0

    await Timer(1, unit="ns")

    expected = 0xFFFFFDA3
    observed = int(dut.imm.value)
    assert observed == expected, (
        f"Expected imm=0x{expected:08X} for instr=0xDA39C6D7 and imm_sel=0x0, "
        f"got 0x{observed:08X}"
    )

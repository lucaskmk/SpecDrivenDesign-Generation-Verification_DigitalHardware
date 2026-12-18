import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_gen_smoke(dut):
    """Smoke test: the I-type immediate of `addi x1,x0,-1` is sign-extended."""
    # The entity has only the ports `instr` (input) and `imm` (output).
    # It is purely combinational, so there is no clock or reset.
    instr_value = 0xFFF00093
    expected_imm = 0xFFFFFFFF

    dut.instr.value = instr_value
    await Timer(1, unit="ns")

    observed_imm = int(dut.imm.value)
    assert observed_imm == expected_imm, (
        f"imm mismatch for instr=0x{instr_value:08X}: "
        f"expected 0x{expected_imm:08X}, observed 0x{observed_imm:08X}"
    )

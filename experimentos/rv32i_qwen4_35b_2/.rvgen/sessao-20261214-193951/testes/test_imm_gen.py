import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_i_sign_extension(dut):
    # imm_gen is purely combinational: no clk, no rst.
    # Drive the single input to a known value and check one direct
    # input-to-output relation: imm_i = sign-extended instr(31 downto 20).
    #
    # instr = 0xFFF00293 -> instr(31 downto 20) = 0xFFF (signed = -1)
    # expected imm_i = 0xFFFFFFFF (sign-extended to 32 bits).
    dut.instr.value = 0xFFF00293
    await Timer(1, unit="ns")  # allow combinational settling

    expected = 0xFFFFFFFF
    observed = int(dut.imm_i.value)
    assert observed == expected, (
        f"imm_i expected {expected:#010x} observed {observed:#010x}"
    )

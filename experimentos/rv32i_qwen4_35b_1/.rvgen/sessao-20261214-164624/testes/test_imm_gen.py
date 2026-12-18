import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_i_sign_extension(dut):
    # imm_gen is purely combinational (no clk, no rst). Drive the only input
    # to a known value whose I-type source field instr(31:20) = 0xFFF, the
    # most negative 12-bit immediate, so sign extension must yield 0xFFFFFFFF.
    dut.instr.value = 0xFFF00093
    await Timer(1, unit="ns")
    expected = 0xFFFFFFFF
    observed = int(dut.imm_i.value)
    assert observed == expected, (
        f"expected imm_i=0x{expected:08X}, observed imm_i=0x{observed:08X}"
    )

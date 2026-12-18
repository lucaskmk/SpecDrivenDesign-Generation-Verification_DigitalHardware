import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_passthrough_32bit(dut):
    # Pure combinational 32-bit pass-through relation:
    # when instr_fetch(1:0) == "11" the word is a 32-bit instruction,
    # so instr32 == instr_fetch, is_compr == 0 and illegal == 0.
    # c_expand has no clock and no reset port; drive the single input
    # to a known value and sample the settled outputs.
    dut.instr_fetch.value = 0x00000013  # legal RV32I NOP (addi x0, x0, 0)
    await Timer(1, unit="ns")
    observed = (
        int(dut.instr32.value),
        int(dut.is_compr.value),
        int(dut.illegal.value),
    )
    assert observed == (0x00000013, 0, 0), (
        f"expected (instr32, is_compr, illegal) = (0x00000013, 0, 0); "
        f"observed (instr32, is_compr, illegal) = "
        f"(0x{observed[0]:08x}, {observed[1]}, {observed[2]})"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_i_sign_extend(dut):
    # Pure combinational relation: drive the single input instr to a known
    # value and check one output. imm_i(11:0) = instr(31 downto 20); with
    # instr = 0x80000000 the 12-bit field is 0x800 and the sign bit is 1,
    # so imm_i sign-extends to 0xFFFFF800.
    dut.instr.value = 0x80000000
    await Timer(1, unit="ns")
    expected = 0xFFFFF800
    observed = int(dut.imm_i.value)
    assert observed == expected, f"imm_i: expected {expected:#010x}, observed {observed:#010x}"

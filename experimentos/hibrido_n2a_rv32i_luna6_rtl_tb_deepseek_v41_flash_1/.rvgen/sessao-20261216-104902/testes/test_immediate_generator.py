import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_i_sign_extension(dut):
    # Drive the single public input to a known value whose I-immediate has
    # its sign bit (instr(31)) set, so imm_i must be sign-extended.
    dut.instr.value = 0x80000000
    await Timer(1, unit="ns")

    assert int(dut.imm_i.value) == 0xFFFFF800, (
        "imm_i expected 0xFFFFF800 for instr = 0x80000000, "
        f"got 0x{int(dut.imm_i.value):08X}"
    )

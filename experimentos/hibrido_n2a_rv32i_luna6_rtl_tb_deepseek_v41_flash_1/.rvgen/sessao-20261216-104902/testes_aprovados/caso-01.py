import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_i_lsb_routing(dut):
    # Assemble a legal I-type arithmetic instruction whose immediate has only
    # its least-significant bit set. For example, addi x1, x0, 1.
    # The immediate is 1, so instr(20) is 1 and all other immediate bits are 0.
    #
    # Encoding of `addi x1, x0, 1`:
    #   imm[11:0] = 0x001, rs1 = x0 = 0, funct3 = 0x0, rd = x1 = 1, opcode = 0x13
    #   word = (0x001 << 20) | (0 << 15) | (0 << 12) | (1 << 7) | 0x13
    #        = 0x00100093
    instr_word = 0x00100093

    # Drive the instruction input.
    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    # The least-significant bit of the I-immediate must be set.
    imm_i_val = int(dut.imm_i.value)
    assert (imm_i_val & 1) == 1, (
        f"imm_i(0) expected 1 for instr = 0x{instr_word:08X}, "
        f"got imm_i = 0x{imm_i_val:08X}"
    )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_s_positive_field(dut):
    # imm_gen is purely combinational: no clk, no rst, no state.
    #
    # Focal behavior: imm_s correctly extracts the S-type immediate field from
    # instr(31 downto 25) (imm[11:5]) and instr(11 downto 7) (imm[4:0]),
    # sign-extends it to 32 bits, and presents it on imm_s.
    #
    # Stimulus: a legal RV32I store instruction whose S-type immediate field is
    # positive and non-zero, while the I-type field instr(31 downto 20) is zero.
    # This isolates the S-field placement from the I-field placement: a design
    # that reused the I-field for imm_s would produce 0 here instead of 16.
    #
    # sb x0, 16(x0) encodes to 0x00000823:
    #   opcode     = 0x23 (STORE)
    #   funct3     = 0    (SB)
    #   rs1        = x0 = 0   (instr(19 downto 15))
    #   rs2        = x0 = 0   (instr(24 downto 20))
    #   imm[11:5]  = 0        (instr(31 downto 25))  -> sign bit instr(31) = 0
    #   imm[4:0]   = 16       (instr(11 downto 7))
    # Therefore the 12-bit S-field {instr(31 downto 25), instr(11 downto 7)}
    # is +16, and the sign-extended 32-bit value is 0x00000010.
    program = assemble_rv32i("sb x0, 16(x0)")
    instr = program[0]  # single instruction at PC 0

    dut.instr.value = instr
    await Timer(1, unit="ns")  # allow combinational settling

    expected = 0x00000010
    observed = int(dut.imm_s.value)
    assert observed == expected, (
        f"imm_s expected {expected:#010x} observed {observed:#010x}"
    )

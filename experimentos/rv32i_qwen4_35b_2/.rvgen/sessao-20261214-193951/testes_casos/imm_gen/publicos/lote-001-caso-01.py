import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_shamt_unsigned_field(dut):
    # imm_gen is purely combinational: no clk, no rst, no state.
    # Focal behavior: shamt = instr(24 downto 20) presented verbatim as an
    # unsigned five-bit field; it is never sign-extended and never negative.
    #
    # Legal RV32I shift-immediate: srai x1, x1, 31
    #   funct7 = 0x20  -> instr(31 downto 25) = 0x20 (non-zero, instr(30) = 1)
    #   shamt field instr(24 downto 20) = 31 (0x1F), a representative non-zero value
    # Expected shamt = 31 (unsigned), confirming shamt is not sign-extended
    # and is not zero. Only shamt is asserted as the focal behavior.
    program = assemble_rv32i("srai x1, x1, 31")
    instr = program[0]
    dut.instr.value = instr
    await Timer(1, unit="ns")  # allow combinational settling

    expected = 31
    observed = int(dut.shamt.value)
    assert observed == expected, (
        f"shamt expected {expected:#04x} observed {observed:#04x} "
        f"(instr={instr:#010x})"
    )

import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_b_extraction(dut):
    # imm_gen is purely combinational: a single input port, no clk, no rst,
    # no state. Drive the one input and observe imm_b after settling.
    #
    # Focal behavior: the B-type immediate field is materialized on the
    # imm_b port as the sign-extended 32-bit signed value of that field.
    #
    # Stimulus: one legal conditional-branch instruction assembled from
    # source. Its target is a nearby forward label, so the B-type field is a
    # small positive non-zero even offset. Because both register operands are
    # x0, the I-type field instr(31 downto 20) is zero in this encoding, so
    # no I-shaped reading can stand in for the B field.
    program = assemble_rv32i("""
        beq x0, x0, target
        addi x1, x1, 1
    target:
        addi x2, x2, 1
    """)

    # Fetch the branch word at the DUT PC (0x00000000).
    instr_word = program[0x00000000]

    # Golden model for imm_b, written directly from the normative placement
    # table (never from the DUT's own expressions):
    #   imm_b(12)   <- instr(31)
    #   imm_b(11)   <- instr(7)
    #   imm_b(10:5) <- instr(30 downto 25)
    #   imm_b(4:1)  <- instr(11 downto 8)
    #   imm_b(0)    = 0
    #   imm_b(31:13) <- sign fill from instr(31)
    word = int(instr_word)
    field = (
        ((word >> 31) & 0x1) << 12
        | ((word >> 7) & 0x1) << 11
        | ((word >> 25) & 0x3F) << 5
        | ((word >> 8) & 0xF) << 1
    )
    # The 13-bit field is signed; its bit 12 is the sign bit.
    if field & 0x1000:
        field -= 0x2000
    expected = field & 0xFFFFFFFF

    # Drive the single stimulus input and let the combinational outputs
    # settle within the timestep.
    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    observed = int(dut.imm_b.value)
    assert observed == expected, (
        f"imm_b expected {expected:#010x} observed {observed:#010x}"
    )

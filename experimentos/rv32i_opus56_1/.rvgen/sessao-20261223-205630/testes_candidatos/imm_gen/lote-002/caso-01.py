import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_gen_sign_bit_clear_zero_extension(dut):
    """With instr[31] = 0, I, S, B and J immediates are extended with zeros."""
    # Upper immediate 0x12345 clears instr[31]; rd = x13 makes the low S and B
    # source fields nonzero. The opcode is irrelevant to format selection.
    program = assemble_rv32i("lui x13, 0x12345")
    instr = program[0]

    # Expected values follow the contract bit mapping:
    #   I: instr[31:20] = 0x123
    #   S: instr[31:25] = 0x09, instr[11:7] = 0x0D
    #   B: instr[7] = 1, instr[30:25] = 0x09, instr[11:8] = 0x6
    #   J: instr[19:12] = 0x45, instr[20] = 1, instr[30:21] = 0x091
    cases = (
        ("I", 0x0, 0x00000123),
        ("S", 0x1, 0x0000012D),
        ("B", 0x2, 0x0000092C),
        ("J", 0x4, 0x00045922),
    )

    dut.instr.value = instr

    for name, imm_sel, expected in cases:
        dut.imm_sel.value = imm_sel
        await Timer(1, unit="ns")

        actual = int(dut.imm.value)
        assert actual == expected, (
            f"{name}-format with instr[31]=0: "
            f"imm_sel=0x{imm_sel:X} instr=0x{instr:08X}: "
            f"expected imm=0x{expected:08X}, got imm=0x{actual:08X}"
        )

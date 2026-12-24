import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_gen_srai_keeps_full_i_field(dut):
    """I format on a legal SRAI outputs all 12 I-field bits, not only shamt."""
    shamt = 0x3
    imm_sel = 0x0
    # I field of SRAI: instr[31:25] = 0x20 maps to imm[11:5], shamt to imm[4:0].
    expected = 0x00000403

    program = assemble_rv32i("srai x1, x1, 3")
    instr = program[0]

    dut.instr.value = instr
    dut.imm_sel.value = imm_sel
    await Timer(1, unit="ns")

    actual = int(dut.imm.value)
    context = f"imm_sel=0x{imm_sel:X} instr=0x{instr:08X}"

    assert actual == expected, (
        f"{context}: expected imm=0x{expected:08X}, got imm=0x{actual:08X}"
    )

    marker = (actual >> 10) & 0x1
    assert marker == 0x1, (
        f"{context}: expected imm[10]=0x1, got imm[10]=0x{marker:X} "
        f"(expected imm=0x{expected:08X}, got imm=0x{actual:08X})"
    )

    low_bits = actual & 0x1F
    assert low_bits == shamt, (
        f"{context}: expected imm[4:0]=0x{shamt:02X}, "
        f"got imm[4:0]=0x{low_bits:02X} "
        f"(expected imm=0x{expected:08X}, got imm=0x{actual:08X})"
    )

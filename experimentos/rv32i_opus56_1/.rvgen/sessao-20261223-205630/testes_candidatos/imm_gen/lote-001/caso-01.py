import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_gen_selector_sweep_fixed_instr(dut):
    """With instr held constant, imm_sel alone selects the immediate format."""
    # This legal instruction matches the T1 word 0xFEDCBA98 in bits 31 down
    # to 7, the only bits any format uses, so that T1 row applies unchanged.
    # Its five format results are nonzero and mutually distinct.
    program = assemble_rv32i("lui x21, 0xFEDCB")
    instr = program[0]

    # (imm_sel, format, expected imm), taken from the normative T1 table.
    sweep = (
        (0x0, "I", 0xFFFFFFED),
        (0x1, "S", 0xFFFFFFF5),
        (0x2, "B", 0xFFFFFFF4),
        (0x3, "U", 0xFEDCB000),
        (0x4, "J", 0xFFFCBFEC),
        (0x5, "reserved", 0x00000000),
        (0x6, "reserved", 0x00000000),
        (0x7, "reserved", 0x00000000),
    )

    # instr is driven once and stays constant for the whole sweep.
    dut.instr.value = instr

    for imm_sel, fmt, expected in sweep:
        dut.imm_sel.value = imm_sel
        await Timer(1, unit="ns")

        actual = int(dut.imm.value)
        assert actual == expected, (
            f"format {fmt}: imm_sel=0x{imm_sel:X} instr=0x{instr:08X}: "
            f"expected imm=0x{expected:08X}, got imm=0x{actual:08X}"
        )

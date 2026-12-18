import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_gen_selector_routing(dut):
    """Verify immediate format routing across all active and reserved imm_sel encodings."""
    program = assemble_rv32i("xori x13, x19, -605")
    instr_word = program[0]

    selector_expectations = [
        (0x0, "I-type", 0xFFFFFDA3),
        (0x1, "S-type", 0xFFFFFDAD),
        (0x2, "B-type", 0xFFFFFDAC),
        (0x3, "U-type", 0xDA39C000),
        (0x4, "J-type", 0xFFF9CDA2),
        (0x5, "reserved", 0x00000000),
        (0x6, "reserved", 0x00000000),
        (0x7, "reserved", 0x00000000),
    ]

    dut.instr.value = instr_word
    for imm_sel, fmt_name, expected in selector_expectations:
        dut.imm_sel.value = imm_sel
        await Timer(1, unit="ns")

        observed = int(dut.imm.value)
        assert observed == expected, (
            f"imm_sel=0x{imm_sel:X} ({fmt_name}) with instr=0x{instr_word:08X}: "
            f"expected imm=0x{expected:08X}, got 0x{observed:08X}"
        )

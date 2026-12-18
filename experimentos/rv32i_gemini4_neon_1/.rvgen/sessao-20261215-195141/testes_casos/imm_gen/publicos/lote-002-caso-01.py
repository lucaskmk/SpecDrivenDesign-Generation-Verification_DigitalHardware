import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_gen_positive_sign_polarity_routing(dut):
    """Verify cleared sign-bit zero extension and routing across all imm_sel encodings."""
    program = assemble_rv32i("ori x13, x19, 1461")
    instr_word = program[0x00000000]

    expected_by_sel = (
        (0x0, "I-type", 0x000005B5),
        (0x1, "S-type", 0x000005AD),
        (0x2, "B-type", 0x00000DAC),
        (0x3, "U-type", 0x5B59E000),
        (0x4, "J-type", 0x0009EDB4),
        (0x5, "reserved", 0x00000000),
        (0x6, "reserved", 0x00000000),
        (0x7, "reserved", 0x00000000),
    )

    dut.instr.value = instr_word
    dut.imm_sel.value = 0x0

    for imm_sel, fmt_name, expected in expected_by_sel:
        dut.imm_sel.value = imm_sel
        await Timer(1, unit="ns")

        observed = int(dut.imm.value)
        assert observed == expected, (
            f"Expected imm=0x{expected:08X} for {fmt_name} (imm_sel=0x{imm_sel:X}, "
            f"instr=0x{instr_word:08X}), got 0x{observed:08X}"
        )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


def _check_immediates(dut, label, expected):
    outputs = (
        ("imm_i", dut.imm_i),
        ("imm_s", dut.imm_s),
        ("imm_b", dut.imm_b),
        ("imm_u", dut.imm_u),
        ("imm_j", dut.imm_j),
    )
    for name, port in outputs:
        observed = int(port.value)
        exp_val = expected[name]
        assert observed == exp_val, (
            f"{label} {name} mismatch: expected 0x{exp_val:08X}, got 0x{observed:08X}"
        )


@cocotb.test()
async def test_imm_gen_asymmetric_format_separation(dut):
    program = assemble_rv32imb_zicond("""\
add x0, x0, x21
add x10, x0, x0
sw x9, -1366(x4)
sw x6, 1365(x4)
lui x5, 174940""")

    vectors = [
        (
            "rs2_only_i_vs_s",
            0x00000000,
            {
                "imm_i": 0x00000015,
                "imm_s": 0x00000000,
                "imm_b": 0x00000000,
                "imm_u": 0x01500000,
                "imm_j": 0x00000814,
            },
        ),
        (
            "rd_only_s_vs_i",
            0x00000004,
            {
                "imm_i": 0x00000000,
                "imm_s": 0x0000000A,
                "imm_b": 0x0000000A,
                "imm_u": 0x00000000,
                "imm_j": 0x00000000,
            },
        ),
        (
            "s_vs_b_sign1_bit7_0",
            0x00000008,
            {
                "imm_i": 0xFFFFFAA9,
                "imm_s": 0xFFFFFAAA,
                "imm_b": 0xFFFFF2AA,
                "imm_u": 0xAA922000,
                "imm_j": 0xFFF22AA8,
            },
        ),
        (
            "s_vs_b_sign0_bit7_1",
            0x0000000C,
            {
                "imm_i": 0x00000546,
                "imm_s": 0x00000555,
                "imm_b": 0x00000D54,
                "imm_u": 0x54622000,
                "imm_j": 0x00022546,
            },
        ),
        (
            "u_vs_j_asymmetric_slices",
            0x00000010,
            {
                "imm_i": 0x000002AB,
                "imm_s": 0x000002A5,
                "imm_b": 0x00000AA4,
                "imm_u": 0x2AB5C000,
                "imm_j": 0x0005CAAA,
            },
        ),
    ]

    for label, pc, expected in vectors:
        dut.instr.value = program[pc]
        await Timer(1, unit="ns")
        _check_immediates(dut, label, expected)

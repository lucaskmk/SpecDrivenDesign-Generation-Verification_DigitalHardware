import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr

VECTOR_PORTS = ("alu_op", "alu_src_b", "wb_sel", "data_width", "branch_op", "csr_op")
SCALAR_PORTS = (
    "alu_src_a",
    "reg_write",
    "data_write",
    "load_unsigned",
    "is_branch",
    "is_jal",
    "is_jalr",
    "is_load",
    "is_csr",
    "is_ecall",
    "is_ebreak",
    "is_mret",
    "is_illegal",
)


def _assert_control_outputs(dut, desc, instr_word, expected):
    for port in VECTOR_PORTS:
        observed = int(getattr(dut, port).value)
        exp = expected[port]
        assert observed == exp, (
            f"{desc} (instr 0x{instr_word:08X}): expected {port}=0x{exp:X}, "
            f"got 0x{observed:X}"
        )

    for port in SCALAR_PORTS:
        observed = int(getattr(dut, port).value)
        exp = expected[port]
        assert observed == exp, (
            f"{desc} (instr 0x{instr_word:08X}): expected {port}={exp}, "
            f"got {observed}"
        )


@cocotb.test()
async def test_control_unit_unconditional_jumps(dut):
    """Verify combinational decoding of RV32I JAL and JALR across all 19 outputs."""
    program = assemble_rv32imcb_zicond_zicsr(
        """start: jal x1, target_fwd
jal x0, target_fwd
target_fwd: jal x5, start
jalr x1, x10, 0
jalr x5, x11, 16
jalr x0, x12, -8"""
    )

    jal_expected = {
        "alu_op": 0x00,
        "alu_src_a": 0,
        "alu_src_b": 0x0,
        "reg_write": 1,
        "wb_sel": 0x2,
        "data_write": 0,
        "data_width": 0x0,
        "load_unsigned": 0,
        "branch_op": 0x0,
        "is_branch": 0,
        "is_jal": 1,
        "is_jalr": 0,
        "is_load": 0,
        "is_csr": 0,
        "csr_op": 0x0,
        "is_ecall": 0,
        "is_ebreak": 0,
        "is_mret": 0,
        "is_illegal": 0,
    }

    jalr_expected = {
        "alu_op": 0x00,
        "alu_src_a": 0,
        "alu_src_b": 0x1,
        "reg_write": 1,
        "wb_sel": 0x2,
        "data_write": 0,
        "data_width": 0x0,
        "load_unsigned": 0,
        "branch_op": 0x0,
        "is_branch": 0,
        "is_jal": 0,
        "is_jalr": 1,
        "is_load": 0,
        "is_csr": 0,
        "csr_op": 0x0,
        "is_ecall": 0,
        "is_ebreak": 0,
        "is_mret": 0,
        "is_illegal": 0,
    }

    expectations = [
        ("JAL x1 positive label offset", jal_expected),
        ("JAL x0 positive label offset", jal_expected),
        ("JAL x5 negative label offset", jal_expected),
        ("JALR x1 base x10 zero offset", jalr_expected),
        ("JALR x5 base x11 positive offset", jalr_expected),
        ("JALR x0 base x12 negative offset", jalr_expected),
    ]

    assembled = []
    pc = min(program) if program else 0
    while pc in program:
        word = program[pc] & 0xFFFFFFFF
        assembled.append(word)
        pc += 4 if (word & 0x3) == 0x3 else 2

    assert len(assembled) == len(expectations), (
        f"Expected {len(expectations)} assembled instructions, got {len(assembled)}"
    )

    for instr_word, (desc, expected) in zip(assembled, expectations):
        dut.instr.value = instr_word & 0xFFFFFFFF
        await Timer(1, unit="ns")
        _assert_control_outputs(dut, desc, instr_word, expected)

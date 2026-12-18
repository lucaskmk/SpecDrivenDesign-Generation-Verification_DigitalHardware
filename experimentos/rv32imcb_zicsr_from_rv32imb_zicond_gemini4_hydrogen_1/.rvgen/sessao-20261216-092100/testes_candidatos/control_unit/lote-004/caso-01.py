import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


def _extract_instructions(program):
    """Reconstruct full instruction words from halfword- or word-addressed maps."""
    is_halfword_map = all(0 <= val <= 0xFFFF for val in program.values())
    words = []
    pc = 0
    max_addr = max(program.keys()) if program else -1
    while pc <= max_addr:
        if is_halfword_map:
            low = program[pc] & 0xFFFF
            if (low & 0x3) == 0x3:
                high = program[pc + 2] & 0xFFFF
                words.append(((high << 16) | low) & 0xFFFFFFFF)
                pc += 4
            else:
                words.append(low)
                pc += 2
        else:
            word = program[pc] & 0xFFFFFFFF
            words.append(word)
            pc += 4 if (word & 0x3) == 0x3 else 2
    return words


@cocotb.test()
async def test_control_unit_mmode_system_decode(dut):
    """Verify combinational decoding of ECALL, EBREAK, and MRET across all 19 output ports."""
    program = assemble_rv32imcb_zicond_zicsr("ecall\nebreak\nmret")
    instr_words = _extract_instructions(program)
    assert len(instr_words) == 3, (
        f"Expected 3 assembled instructions, got {len(instr_words)}"
    )

    cases = [
        ("ECALL", instr_words[0], 1, 0, 0),
        ("EBREAK", instr_words[1], 0, 1, 0),
        ("MRET", instr_words[2], 0, 0, 1),
    ]

    expected_vectors = {
        "alu_op": (0x00, 2),
        "alu_src_b": (0x0, 1),
        "wb_sel": (0x0, 1),
        "data_width": (0x0, 1),
        "branch_op": (0x0, 1),
        "csr_op": (0x0, 1),
    }

    expected_scalars_zero = (
        "alu_src_a",
        "reg_write",
        "data_write",
        "load_unsigned",
        "is_branch",
        "is_jal",
        "is_jalr",
        "is_load",
        "is_csr",
        "is_illegal",
    )

    for mnemonic, instr_word, exp_ecall, exp_ebreak, exp_mret in cases:
        dut.instr.value = instr_word & 0xFFFFFFFF
        await Timer(1, unit="ns")

        obs_ecall = int(dut.is_ecall.value)
        obs_ebreak = int(dut.is_ebreak.value)
        obs_mret = int(dut.is_mret.value)

        assert obs_ecall == exp_ecall, (
            f"{mnemonic}: expected is_ecall={exp_ecall}, got {obs_ecall}"
        )
        assert obs_ebreak == exp_ebreak, (
            f"{mnemonic}: expected is_ebreak={exp_ebreak}, got {obs_ebreak}"
        )
        assert obs_mret == exp_mret, (
            f"{mnemonic}: expected is_mret={exp_mret}, got {obs_mret}"
        )

        for port_name in expected_scalars_zero:
            observed = int(getattr(dut, port_name).value)
            assert observed == 0, (
                f"{mnemonic}: expected {port_name}=0, got {observed}"
            )

        for port_name, (expected_val, hex_width) in expected_vectors.items():
            observed = int(getattr(dut, port_name).value)
            assert observed == expected_val, (
                f"{mnemonic}: expected {port_name}=0x{expected_val:0{hex_width}X}, "
                f"got 0x{observed:0{hex_width}X}"
            )

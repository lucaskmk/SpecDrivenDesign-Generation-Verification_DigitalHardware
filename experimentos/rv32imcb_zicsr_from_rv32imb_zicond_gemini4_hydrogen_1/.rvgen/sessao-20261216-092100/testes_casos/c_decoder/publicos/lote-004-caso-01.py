import cocotb
from cocotb.triggers import Timer


def _parse_reg(token: str) -> int:
    name = token.strip().lower()
    if not name.startswith("x") or not name[1:].isdigit():
        raise ValueError(f"Unsupported register token: {token!r}")
    reg = int(name[1:])
    if not (0 <= reg <= 31):
        raise ValueError(f"Register index out of range: {reg}")
    return reg


def _assemble_c_addi(source: str) -> int:
    """Assemble a single legal RV32C C.ADDI instruction into its 16-bit encoding."""
    parts = source.strip().replace(",", " ").split()
    if len(parts) != 3 or parts[0].lower() != "c.addi":
        raise ValueError(f"Expected 'c.addi rd, imm', got: {source!r}")
    rd = _parse_reg(parts[1])
    imm = int(parts[2], 0)
    if rd == 0:
        raise ValueError("Non-zero destination register required for non-HINT C.ADDI")
    if imm == 0 or not (-32 <= imm <= 31):
        raise ValueError(f"Non-zero 6-bit signed immediate required, got: {imm}")
    imm_bit5 = (imm >> 5) & 0x1
    imm_low5 = imm & 0x1F
    return (0x0 << 13) | (imm_bit5 << 12) | (rd << 7) | (imm_low5 << 2) | 0x1


def _assemble_rv32i_addi(source: str) -> int:
    """Assemble a single legal RV32I ADDI instruction into its 32-bit encoding."""
    parts = source.strip().replace(",", " ").split()
    if len(parts) != 4 or parts[0].lower() != "addi":
        raise ValueError(f"Expected 'addi rd, rs1, imm', got: {source!r}")
    rd = _parse_reg(parts[1])
    rs1 = _parse_reg(parts[2])
    imm = int(parts[3], 0)
    if not (-2048 <= imm <= 2047):
        raise ValueError(f"12-bit signed immediate out of range: {imm}")
    return ((imm & 0xFFF) << 20) | (rs1 << 15) | (0x0 << 12) | (rd << 7) | 0x13


@cocotb.test()
async def test_c_decoder_c_addi_negative_sign_extension(dut):
    """Verify 6-bit sign-bit replication into upper immediate bits for negative C.ADDI."""
    # Pairs of (rd, pos_imm, neg_imm) where pos_imm and neg_imm share imm[4:0]
    # and differ strictly in the compressed sign bit ci(12), avoiding rd=x0 or imm=0 HINTs.
    cases = [
        ("x10", 1, -31),
        ("x1", 31, -1),
        ("x21", 21, -11),
        ("x31", 10, -22),
    ]

    for reg_name, pos_imm, neg_imm in cases:
        reg_idx = _parse_reg(reg_name)

        pos_ci = _assemble_c_addi(f"c.addi {reg_name}, {pos_imm}")
        neg_ci = _assemble_c_addi(f"c.addi {reg_name}, {neg_imm}")
        assert (pos_ci ^ neg_ci) == 0x1000, (
            f"Pair ({reg_name}, {pos_imm}, {neg_imm}) must differ only in ci(12) (0x1000), "
            f"got pos=0x{pos_ci:04X}, neg=0x{neg_ci:04X}"
        )

        expected_pos = _assemble_rv32i_addi(f"addi {reg_name}, {reg_name}, {pos_imm}")
        expected_neg = _assemble_rv32i_addi(f"addi {reg_name}, {reg_name}, {neg_imm}")

        observed_pair = {}
        for label, ci_word, expected_32, expected_sext in (
            ("positive", pos_ci, expected_pos, 0x00),
            ("negative", neg_ci, expected_neg, 0x7F),
        ):
            dut.instr_raw.value = ci_word
            await Timer(1, unit="ns")

            obs_32 = int(dut.instr_32.value)
            obs_comp = int(dut.is_compressed.value)
            obs_illegal = int(dut.c_illegal.value)

            assert obs_comp == 1, (
                f"[{reg_name} {label} ci=0x{ci_word:04X}] Expected is_compressed=1, got {obs_comp}"
            )
            assert obs_illegal == 0, (
                f"[{reg_name} {label} ci=0x{ci_word:04X}] Expected c_illegal=0, got {obs_illegal}"
            )
            assert obs_32 == expected_32, (
                f"[{reg_name} {label} ci=0x{ci_word:04X}] Expected instr_32=0x{expected_32:08X}, "
                f"got 0x{obs_32:08X}"
            )

            sext_bits = (obs_32 >> 25) & 0x7F
            low_imm = (obs_32 >> 20) & 0x1F
            rs1_field = (obs_32 >> 15) & 0x1F
            funct3_field = (obs_32 >> 12) & 0x7
            rd_field = (obs_32 >> 7) & 0x1F
            opcode_field = obs_32 & 0x7F

            assert sext_bits == expected_sext, (
                f"[{reg_name} {label}] Expected upper sign-extension bits 0x{expected_sext:02X}, "
                f"got 0x{sext_bits:02X}"
            )
            assert (low_imm, rs1_field, funct3_field, rd_field, opcode_field) == (
                pos_imm & 0x1F,
                reg_idx,
                0x0,
                reg_idx,
                0x13,
            ), (
                f"[{reg_name} {label}] Preserved fields mismatch: expected "
                f"(imm4_0=0x{pos_imm & 0x1F:02X}, rs1=0x{reg_idx:02X}, funct3=0x0, rd=0x{reg_idx:02X}, opcode=0x13), "
                f"got (imm4_0=0x{low_imm:02X}, rs1=0x{rs1_field:02X}, funct3=0x{funct3_field:01X}, "
                f"rd=0x{rd_field:02X}, opcode=0x{opcode_field:02X})"
            )

            observed_pair[label] = obs_32

        assert (observed_pair["negative"] ^ observed_pair["positive"]) == 0xFE000000, (
            f"[{reg_name}] Expected positive/negative outputs to differ only in upper 7 sign-extension bits "
            f"(0xFE000000), got diff=0x{observed_pair['negative'] ^ observed_pair['positive']:08X}"
        )

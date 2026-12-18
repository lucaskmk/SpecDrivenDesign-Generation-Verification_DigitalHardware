import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def _encode_i_type(
    imm: int, rs1: int, rd: int, funct3: int = 0x0, opcode: int = 0x13
) -> int:
    """Encode a 32-bit RV32I I-type instruction word directly."""
    return (
        ((imm & 0xFFF) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    ) & 0xFFFFFFFF


def _encode_s_type(
    imm: int, rs2: int, rs1: int, funct3: int = 0x2, opcode: int = 0x23
) -> int:
    """Encode a 32-bit RV32I S-type instruction word directly."""
    imm_12 = imm & 0xFFF
    bits_11_5 = (imm_12 >> 5) & 0x7F
    bits_4_0 = imm_12 & 0x1F
    return (
        (bits_11_5 << 25)
        | ((rs2 & 0x1F) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | (bits_4_0 << 7)
        | (opcode & 0x7F)
    ) & 0xFFFFFFFF


def _encode_b_type(
    imm: int, rs2: int, rs1: int, funct3: int = 0x1, opcode: int = 0x63
) -> int:
    """Encode a 32-bit RV32I B-type instruction word directly without branch relaxation."""
    imm_13 = imm & 0x1FFF
    bit_12 = (imm_13 >> 12) & 0x1
    bits_10_5 = (imm_13 >> 5) & 0x3F
    bits_4_1 = (imm_13 >> 1) & 0xF
    bit_11 = (imm_13 >> 11) & 0x1
    return (
        (bit_12 << 31)
        | (bits_10_5 << 25)
        | ((rs2 & 0x1F) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((funct3 & 0x7) << 12)
        | (bits_4_1 << 8)
        | (bit_11 << 7)
        | (opcode & 0x7F)
    ) & 0xFFFFFFFF


def _encode_u_type(imm: int, rd: int, opcode: int = 0x37) -> int:
    """Encode a 32-bit RV32I U-type instruction word directly from a 32-bit U-immediate."""
    return (
        (imm & 0xFFFFF000) | ((rd & 0x1F) << 7) | (opcode & 0x7F)
    ) & 0xFFFFFFFF


def _encode_j_type(imm: int, rd: int, opcode: int = 0x6F) -> int:
    """Encode a 32-bit RV32I J-type instruction word directly without jump relaxation."""
    imm_21 = imm & 0x1FFFFF
    bit_20 = (imm_21 >> 20) & 0x1
    bits_10_1 = (imm_21 >> 1) & 0x3FF
    bit_11 = (imm_21 >> 11) & 0x1
    bits_19_12 = (imm_21 >> 12) & 0xFF
    return (
        (bit_20 << 31)
        | (bits_10_1 << 21)
        | (bit_11 << 20)
        | (bits_19_12 << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    ) & 0xFFFFFFFF


def _sext(val: int, bits: int) -> int:
    """Sign-extend an N-bit value to a 32-bit unsigned integer."""
    sign_bit = 1 << (bits - 1)
    masked = val & ((1 << bits) - 1)
    if masked & sign_bit:
        masked -= 1 << bits
    return masked & 0xFFFFFFFF


def _expected_immediates(instr: int) -> dict:
    """Compute the RV32I reference immediates for a 32-bit instruction word."""
    imm_i = _sext((instr >> 20) & 0xFFF, 12)
    imm_s = _sext((((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F), 12)
    imm_b = _sext(
        (((instr >> 31) & 0x1) << 12)
        | (((instr >> 7) & 0x1) << 11)
        | (((instr >> 25) & 0x3F) << 5)
        | (((instr >> 8) & 0xF) << 1),
        13,
    )
    imm_u = instr & 0xFFFFF000
    imm_j = _sext(
        (((instr >> 31) & 0x1) << 20)
        | (((instr >> 12) & 0xFF) << 12)
        | (((instr >> 20) & 0x1) << 11)
        | (((instr >> 21) & 0x3FF) << 1),
        21,
    )
    return {
        "imm_i": imm_i,
        "imm_s": imm_s,
        "imm_b": imm_b,
        "imm_u": imm_u,
        "imm_j": imm_j,
    }


def _read_immediates(dut):
    """Sample all five immediate output ports as 32-bit unsigned integers."""
    return {
        "imm_i": int(dut.imm_i.value),
        "imm_s": int(dut.imm_s.value),
        "imm_b": int(dut.imm_b.value),
        "imm_u": int(dut.imm_u.value),
        "imm_j": int(dut.imm_j.value),
    }


@cocotb.test()
async def test_imm_gen_sign_extension_polarity_asymmetric_payload(dut):
    """Verify toggling instr(31) over fixed asymmetric payloads across all five formats."""
    sign_flip_masks = {
        "imm_i": 0xFFFFF800,
        "imm_s": 0xFFFFF800,
        "imm_b": 0xFFFFF000,
        "imm_u": 0x80000000,
        "imm_j": 0xFFF00000,
    }
    forced_zero_masks = {
        "imm_b": 0x00000001,
        "imm_u": 0x00000FFF,
        "imm_j": 0x00000001,
    }

    cases = [
        (
            "I-type",
            assemble_rv32i("addi x11, x5, 1385")[0],
            assemble_rv32i("addi x11, x5, -663")[0],
            "imm_i",
            0x00000569,
            0xFFFFFD69,
        ),
        (
            "S-type",
            assemble_rv32i("sw x13, 1387(x6)")[0],
            assemble_rv32i("sw x13, -661(x6)")[0],
            "imm_s",
            0x0000056B,
            0xFFFFFD6B,
        ),
        (
            "B-type",
            _encode_b_type(0x00000D6A, rs2=13, rs1=6, funct3=0x1, opcode=0x63),
            _encode_b_type(0xFFFFFD6A, rs2=13, rs1=6, funct3=0x1, opcode=0x63),
            "imm_b",
            0x00000D6A,
            0xFFFFFD6A,
        ),
        (
            "U-type",
            assemble_rv32i("lui x11, 354652")[0],
            assemble_rv32i("lui x11, 878940")[0],
            "imm_u",
            0x5695C000,
            0xD695C000,
        ),
        (
            "J-type",
            _encode_j_type(0x0005CD68, rd=11, opcode=0x6F),
            _encode_j_type(0xFFF5CD68, rd=11, opcode=0x6F),
            "imm_j",
            0x0005CD68,
            0xFFF5CD68,
        ),
    ]

    for fmt, instr_pos, instr_neg, target_port, exp_pos, exp_neg in cases:
        dut.instr.value = instr_pos & 0xFFFFFFFF
        await Timer(1, unit="ns")
        obs_pos = _read_immediates(dut)

        dut.instr.value = instr_neg & 0xFFFFFFFF
        await Timer(1, unit="ns")
        obs_neg = _read_immediates(dut)

        assert obs_pos[target_port] == exp_pos, (
            f"{fmt} positive: expected {target_port}=0x{exp_pos:08X}, "
            f"got 0x{obs_pos[target_port]:08X}"
        )
        assert obs_neg[target_port] == exp_neg, (
            f"{fmt} negative: expected {target_port}=0x{exp_neg:08X}, "
            f"got 0x{obs_neg[target_port]:08X}"
        )

        for port, flip_mask in sign_flip_masks.items():
            pos_val = obs_pos[port]
            neg_val = obs_neg[port]

            assert (pos_val & flip_mask) == 0x00000000, (
                f"{fmt} positive {port}: expected sign-extension "
                f"region (mask 0x{flip_mask:08X}) to be 0x00000000, "
                f"got 0x{pos_val:08X}"
            )
            assert (neg_val & flip_mask) == flip_mask, (
                f"{fmt} negative {port}: expected sign-extension "
                f"region (mask 0x{flip_mask:08X}) to be 0x{flip_mask:08X}, "
                f"got 0x{neg_val:08X}"
            )
            assert (pos_val ^ neg_val) == flip_mask, (
                f"{fmt} sign toggle on {port}: expected XOR delta "
                f"0x{flip_mask:08X} (sign-extension flip with payload preserved), "
                f"got 0x{(pos_val ^ neg_val):08X} "
                f"(pos=0x{pos_val:08X}, neg=0x{neg_val:08X})"
            )

        for port, zero_mask in forced_zero_masks.items():
            assert (obs_pos[port] & zero_mask) == 0x00000000, (
                f"{fmt} positive {port}: expected forced-zero bits "
                f"(mask 0x{zero_mask:08X}) to be 0x00000000, "
                f"got 0x{obs_pos[port]:08X}"
            )
            assert (obs_neg[port] & zero_mask) == 0x00000000, (
                f"{fmt} negative {port}: expected forced-zero bits "
                f"(mask 0x{zero_mask:08X}) to be 0x00000000, "
                f"got 0x{obs_neg[port]:08X}"
            )


@cocotb.test()
async def test_imm_gen_walking_1_and_walking_0_routing(dut):
    """Verify exact bit routing for all five formats using walking-1 and walking-0 patterns."""
    patterns = [
        ("walking-1", bit, (1 << bit) & 0xFFFFFFFF) for bit in range(32)
    ] + [
        ("walking-0", bit, (~(1 << bit)) & 0xFFFFFFFF) for bit in range(32)
    ]

    for kind, bit, instr_val in patterns:
        dut.instr.value = instr_val
        await Timer(1, unit="ns")
        obs = _read_immediates(dut)
        exp = _expected_immediates(instr_val)

        for port, exp_val in exp.items():
            assert obs[port] == exp_val, (
                f"{kind} bit {bit} (instr=0x{instr_val:08X}) {port}: "
                f"expected 0x{exp_val:08X}, got 0x{obs[port]:08X}"
            )


@cocotb.test()
async def test_imm_gen_non_participating_bit_isolation(dut):
    """Verify non-participating instruction fields do not alter each immediate output."""
    cases = [
        (
            "imm_i",
            _encode_i_type(0x00000A5A, rs1=0, rd=0, funct3=0x0, opcode=0x00),
            0x000FFFFF,
            0xFFFFFA5A,
        ),
        (
            "imm_s",
            _encode_s_type(0x000005A5, rs2=0, rs1=0, funct3=0x0, opcode=0x00),
            0x01FFF07F,
            0x000005A5,
        ),
        (
            "imm_b",
            _encode_b_type(0x00001A5A, rs2=0, rs1=0, funct3=0x0, opcode=0x00),
            0x01FFF07F,
            0xFFFFFA5A,
        ),
        (
            "imm_u",
            _encode_u_type(0xA5A5A000, rd=0, opcode=0x00),
            0x00000FFF,
            0xA5A5A000,
        ),
        (
            "imm_j",
            _encode_j_type(0x0015A5A6, rd=0, opcode=0x00),
            0x00000FFF,
            0xFFF5A5A6,
        ),
    ]

    noise_masks = [0x00000000, 0xFFFFFFFF, 0xAAAAAAAA, 0x55555555]

    for port, base_instr, non_part_mask, exp_val in cases:
        for noise in noise_masks:
            instr_val = (base_instr | (noise & non_part_mask)) & 0xFFFFFFFF
            dut.instr.value = instr_val
            await Timer(1, unit="ns")
            obs = _read_immediates(dut)
            assert obs[port] == exp_val, (
                f"{port} isolation with noise 0x{noise:08X} (instr=0x{instr_val:08X}): "
                f"expected 0x{exp_val:08X}, got 0x{obs[port]:08X}"
            )


@cocotb.test()
async def test_imm_gen_boundary_extremes(dut):
    """Verify all-zero, all-one, maximum positive, and minimum negative immediate extremes."""
    boundary_cases = [
        (
            "all-zeros",
            0x00000000,
            {
                "imm_i": 0x00000000,
                "imm_s": 0x00000000,
                "imm_b": 0x00000000,
                "imm_u": 0x00000000,
                "imm_j": 0x00000000,
            },
        ),
        (
            "all-ones",
            0xFFFFFFFF,
            {
                "imm_i": 0xFFFFFFFF,
                "imm_s": 0xFFFFFFFF,
                "imm_b": 0xFFFFFFFE,
                "imm_u": 0xFFFFF000,
                "imm_j": 0xFFFFFFFE,
            },
        ),
        (
            "max-positive-all-formats",
            0x7FFFFFFF,
            {
                "imm_i": 0x000007FF,
                "imm_s": 0x000007FF,
                "imm_b": 0x00000FFE,
                "imm_u": 0x7FFFF000,
                "imm_j": 0x000FFFFE,
            },
        ),
        (
            "min-negative-all-formats",
            0x80000000,
            {
                "imm_i": 0xFFFFF800,
                "imm_s": 0xFFFFF800,
                "imm_b": 0xFFFFF000,
                "imm_u": 0x80000000,
                "imm_j": 0xFFF00000,
            },
        ),
    ]

    for label, instr_val, expected in boundary_cases:
        dut.instr.value = instr_val & 0xFFFFFFFF
        await Timer(1, unit="ns")
        obs = _read_immediates(dut)
        for port, exp_val in expected.items():
            assert obs[port] == exp_val, (
                f"{label} (instr=0x{instr_val:08X}) {port}: "
                f"expected 0x{exp_val:08X}, got 0x{obs[port]:08X}"
            )

import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(source: str) -> int:
    """Assemble the legal LUI source used by this test."""
    fields = source.replace(",", " ").split()
    if len(fields) != 3 or fields[0].lower() != "lui":
        raise ValueError(f"unsupported RV32I source: {source}")

    rd_text = fields[1].lower()
    if not rd_text.startswith("x"):
        raise ValueError(f"expected a register name, got {fields[1]}")
    rd = int(rd_text[1:], 10)
    imm = int(fields[2], 0)

    if not 0 <= rd <= 31 or not 0 <= imm <= 0xFFFFF:
        raise ValueError(f"LUI operand out of range: {source}")

    return (imm << 12) | (rd << 7) | 0x37


def sign_extend(value: int, width: int) -> int:
    sign_bit = 1 << (width - 1)
    return (value ^ sign_bit) - sign_bit


def immediate_oracle(instr: int) -> tuple[int, int, int, int, int]:
    imm_i = sign_extend((instr >> 20) & 0xFFF, 12)
    imm_s_bits = (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
    imm_s = sign_extend(imm_s_bits, 12)

    imm_b_bits = (
        (((instr >> 31) & 1) << 12)
        | (((instr >> 7) & 1) << 11)
        | (((instr >> 25) & 0x3F) << 5)
        | (((instr >> 8) & 0xF) << 1)
    )
    imm_b = sign_extend(imm_b_bits, 13)

    imm_u = instr & 0xFFFFF000

    imm_j_bits = (
        (((instr >> 31) & 1) << 20)
        | (((instr >> 12) & 0xFF) << 12)
        | (((instr >> 20) & 1) << 11)
        | (((instr >> 21) & 0x3FF) << 1)
    )
    imm_j = sign_extend(imm_j_bits, 21)

    return tuple(value & 0xFFFFFFFF for value in (imm_i, imm_s, imm_b, imm_u, imm_j))


@cocotb.test()
async def test_lui_bit_12_routes_to_u_and_j_immediates(dut):
    instructions = (
        assemble_rv32i("lui x5, 0x12344"),
        assemble_rv32i("lui x5, 0x12345"),
    )
    observed_outputs = []

    for instr in instructions:
        dut.instr.value = instr
        await Timer(1, unit="ns")

        observed = (
            int(dut.imm_i.value),
            int(dut.imm_s.value),
            int(dut.imm_b.value),
            int(dut.imm_u.value),
            int(dut.imm_j.value),
        )
        expected = immediate_oracle(instr)
        assert observed == expected, (
            f"instr 0x{instr:08X}: expected "
            f"{[f'0x{x:08X}' for x in expected]}, observed "
            f"{[f'0x{x:08X}' for x in observed]}"
        )
        observed_outputs.append(observed)

    first, second = observed_outputs
    assert second[3] ^ first[3] == 0x00001000, (
        f"expected imm_u to change by 0x00001000, observed "
        f"0x{first[3]:08X} then 0x{second[3]:08X}"
    )
    assert second[4] ^ first[4] == 0x00001000, (
        f"expected imm_j to change by 0x00001000, observed "
        f"0x{first[4]:08X} then 0x{second[4]:08X}"
    )
    for index, name in enumerate(("imm_i", "imm_s", "imm_b")):
        assert first[index] == second[index], (
            f"expected {name} unchanged, observed "
            f"0x{first[index]:08X} then 0x{second[index]:08X}"
        )

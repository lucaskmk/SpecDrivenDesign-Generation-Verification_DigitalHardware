import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(asm):
    """Minimal assembler for U-type instructions used in this test."""
    asm = asm.strip()
    if asm.startswith("lui"):
        parts = asm.replace(",", " ").split()
        rd = int(parts[1][1:])  # remove 'x'
        imm = int(parts[2], 0) & 0xFFFFF
        return (imm << 12) | (rd << 7) | 0x37
    elif asm.startswith("auipc"):
        parts = asm.replace(",", " ").split()
        rd = int(parts[1][1:])
        imm = int(parts[2], 0) & 0xFFFFF
        return (imm << 12) | (rd << 7) | 0x17
    else:
        raise ValueError(f"Unsupported instruction: {asm}")


@cocotb.test()
async def test_imm_u_routing_and_zero_fill(dut):
    """Check imm_u routing and zero fill for U-type instructions."""
    # Patterns for the 20-bit U immediate field (instr(31 downto 12))
    patterns = [0x00000, 0x00001, 0x7FFFF, 0x80000, 0xFFFFF, 0x12345]

    for imm20 in patterns:
        expected_imm_u = (imm20 << 12) & 0xFFFFFFFF

        # Baseline: LUI with rd = x5
        instr = assemble_rv32i(f"lui x5, 0x{imm20:05X}")
        dut.instr.value = instr
        await Timer(1, unit="ns")
        observed = int(dut.imm_u.value)
        assert observed == expected_imm_u, (
            f"imm_u expected 0x{expected_imm_u:08X}, observed 0x{observed:08X} "
            f"for instr=0x{instr:08X} (lui x5, 0x{imm20:05X})"
        )
        # Zero fill check
        assert (observed & 0xFFF) == 0, (
            f"imm_u low 12 bits expected 0x000, observed 0x{observed & 0xFFF:03X} "
            f"for instr=0x{instr:08X}"
        )

        # Vary rd (bits 11:7) to confirm it does not affect imm_u
        for rd in [1, 31]:
            instr_rd = assemble_rv32i(f"lui x{rd}, 0x{imm20:05X}")
            dut.instr.value = instr_rd
            await Timer(1, unit="ns")
            observed_rd = int(dut.imm_u.value)
            assert observed_rd == expected_imm_u, (
                f"imm_u expected 0x{expected_imm_u:08X}, observed 0x{observed_rd:08X} "
                f"for instr=0x{instr_rd:08X} (lui x{rd}, 0x{imm20:05X})"
            )

        # Vary opcode (bits 6:0) using AUIPC to confirm it does not affect imm_u
        instr_op = assemble_rv32i(f"auipc x5, 0x{imm20:05X}")
        dut.instr.value = instr_op
        await Timer(1, unit="ns")
        observed_op = int(dut.imm_u.value)
        assert observed_op == expected_imm_u, (
            f"imm_u expected 0x{expected_imm_u:08X}, observed 0x{observed_op:08X} "
            f"for instr=0x{instr_op:08X} (auipc x5, 0x{imm20:05X})"
        )

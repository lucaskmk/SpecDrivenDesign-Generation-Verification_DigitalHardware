import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def _expected_immediates(instr: int) -> dict[str, int]:
    sign = (instr >> 31) & 0x1
    sign_31_12 = 0xFFFFF000 if sign else 0x00000000
    sign_31_20 = 0xFFF00000 if sign else 0x00000000

    imm_i = sign_31_12 | ((instr >> 20) & 0xFFF)
    imm_s = sign_31_12 | (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
    imm_b = (
        sign_31_12
        | (((instr >> 7) & 0x1) << 11)
        | (((instr >> 25) & 0x3F) << 5)
        | (((instr >> 8) & 0xF) << 1)
    )
    imm_u = instr & 0xFFFFF000
    imm_j = (
        sign_31_20
        | (instr & 0xFF000)
        | (((instr >> 20) & 0x1) << 11)
        | (((instr >> 21) & 0x3FF) << 1)
    )

    return {
        "imm_i": imm_i,
        "imm_s": imm_s,
        "imm_b": imm_b,
        "imm_u": imm_u,
        "imm_j": imm_j,
    }


@cocotb.test()
async def test_imm_gen_single_bit_routing_sweep(dut):
    """Verify single-bit routing, slice ordering, sign extension, and constant zeros."""
    program = assemble_rv32i(
        "addi x1, x0, 1\n"
        "beq x0, x0, done\n"
        "done: jal x0, done"
    )
    for pc, instr_word in sorted(program.items()):
        dut.instr.value = instr_word
        await Timer(1, unit="ns")
        expected = _expected_immediates(instr_word)
        for port_name, exp_val in expected.items():
            obs_val = int(getattr(dut, port_name).value)
            assert obs_val == exp_val, (
                f"[program pc=0x{pc:08X}] instr=0x{instr_word:08X}: "
                f"expected {port_name}=0x{exp_val:08X}, got 0x{obs_val:08X}"
            )

    backgrounds = (
        ("walking_1", 0x00000000),
        ("walking_0", 0xFFFFFFFF),
    )

    for mode, background in backgrounds:
        dut.instr.value = background
        await Timer(1, unit="ns")

        base_expected = _expected_immediates(background)
        for port_name, exp_val in base_expected.items():
            obs_val = int(getattr(dut, port_name).value)
            assert obs_val == exp_val, (
                f"[{mode}] baseline instr=0x{background:08X}: "
                f"expected {port_name}=0x{exp_val:08X}, got 0x{obs_val:08X}"
            )

        for bit in range(32):
            instr_val = background ^ (0x1 << bit)
            dut.instr.value = instr_val
            await Timer(1, unit="ns")

            expected = _expected_immediates(instr_val)
            for port_name, exp_val in expected.items():
                obs_val = int(getattr(dut, port_name).value)
                assert obs_val == exp_val, (
                    f"[{mode}] bit={bit} instr=0x{instr_val:08X}: "
                    f"expected {port_name}=0x{exp_val:08X}, got 0x{obs_val:08X}"
                )

            obs_b = int(dut.imm_b.value)
            obs_j = int(dut.imm_j.value)
            obs_u = int(dut.imm_u.value)
            assert (obs_b & 0x1) == 0x0, (
                f"[{mode}] bit={bit} instr=0x{instr_val:08X}: "
                f"imm_b LSB must remain 0x0, got 0x{obs_b:08X}"
            )
            assert (obs_j & 0x1) == 0x0, (
                f"[{mode}] bit={bit} instr=0x{instr_val:08X}: "
                f"imm_j LSB must remain 0x0, got 0x{obs_j:08X}"
            )
            assert (obs_u & 0xFFF) == 0x000, (
                f"[{mode}] bit={bit} instr=0x{instr_val:08X}: "
                f"imm_u lower 12 bits must remain 0x000, got 0x{obs_u:08X}"
            )

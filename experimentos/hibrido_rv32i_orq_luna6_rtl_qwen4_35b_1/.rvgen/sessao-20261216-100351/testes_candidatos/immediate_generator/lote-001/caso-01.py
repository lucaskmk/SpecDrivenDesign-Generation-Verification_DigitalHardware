import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_instr_bit_12_routes_to_u_and_j(dut):
    def sign_extend(value, width):
        sign_bit = 1 << (width - 1)
        return (value ^ sign_bit) - sign_bit

    def reference_immediates(instr):
        imm_i = sign_extend((instr >> 20) & 0xFFF, 12)

        imm_s_bits = (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
        imm_s = sign_extend(imm_s_bits, 12)

        imm_b_bits = (
            (((instr >> 31) & 0x1) << 12)
            | (((instr >> 7) & 0x1) << 11)
            | (((instr >> 25) & 0x3F) << 5)
            | (((instr >> 8) & 0xF) << 1)
        )
        imm_b = sign_extend(imm_b_bits, 13)

        imm_u = instr & 0xFFFFF000

        imm_j_bits = (
            (((instr >> 31) & 0x1) << 20)
            | (((instr >> 12) & 0xFF) << 12)
            | (((instr >> 20) & 0x1) << 11)
            | (((instr >> 21) & 0x3FF) << 1)
        )
        imm_j = sign_extend(imm_j_bits, 21)

        return tuple(value & 0xFFFFFFFF for value in (imm_i, imm_s, imm_b, imm_u, imm_j))

    # This legal LUI instruction sets instr(12) in its immediate field.
    program = assemble_rv32i("lui x0, 1")
    instruction = program[0]
    assert (instruction >> 12) & 1, "assembled instruction must have instr(12) set"

    dut.instr.value = instruction
    await Timer(1, unit="ns")

    expected = reference_immediates(instruction)
    observed = (
        int(dut.imm_i.value),
        int(dut.imm_s.value),
        int(dut.imm_b.value),
        int(dut.imm_u.value),
        int(dut.imm_j.value),
    )
    assert observed == expected, (
        f"expected {[f'0x{value:08X}' for value in expected]}, "
        f"observed {[f'0x{value:08X}' for value in observed]}"
    )

import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def imm_gen_u_type_upper_field_and_zero_low(dut):
    # Legal U-type source: LUI with a non-zero upper 20-bit immediate and a
    # non-zero rd field (x5), so instr(31:12) and instr(11:0) are both non-zero.
    program = assemble_rv32i("lui x5, 0x12345\n")
    # imm_gen has no PC port; the single assembled instruction is at address 0.
    instr_word = program[0]

    # Drive the only public input and allow combinational propagation.
    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    observed = int(dut.imm_u.value)
    expected = instr_word & 0xFFFFF000  # upper 20 bits copied, lower 12 bits zero

    observed_upper = (observed >> 12) & 0xFFFFF
    instr_upper = (instr_word >> 12) & 0xFFFFF
    assert observed_upper == instr_upper, (
        f"imm_u(31:12) expected 0x{instr_upper:05X}, observed 0x{observed_upper:05X}"
    )

    observed_lower = observed & 0xFFF
    assert observed_lower == 0x0, (
        f"imm_u(11:0) expected 0x000, observed 0x{observed_lower:03X}"
    )

    assert observed == expected, (
        f"imm_u expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

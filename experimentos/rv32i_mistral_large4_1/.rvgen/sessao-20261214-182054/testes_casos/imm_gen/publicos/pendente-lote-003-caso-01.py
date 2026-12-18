import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def imm_gen_b_type_reassembly(dut):
    # Legal B-type branch with a negative, in-range, even offset. A backward
    # label makes the assembler emit a negative B immediate, so instr(31),
    # instr(7), instr(30:25), and instr(11:8) are all non-zero.
    program = assemble_rv32i(
        "loop:\n"
        "addi x1, x1, 1\n"
        "addi x2, x2, 1\n"
        "bne x1, x2, loop"
    )
    instr_word = next(w for w in program.values() if (w & 0x7F) == 0x63)
    instr_word &= 0xFFFFFFFF  # keep the driven 32-bit port value in range

    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    instr_val = int(dut.instr.value)
    imm_b = int(dut.imm_b.value)

    # B-type reassembly: scattered fields, forced LSB zero, sign extension.
    assert ((imm_b >> 12) & 0x1) == ((instr_val >> 31) & 0x1), (
        f"imm_b(12) expected instr(31)=0x{(instr_val >> 31) & 0x1:X}, "
        f"observed 0x{(imm_b >> 12) & 0x1:X} with imm_b=0x{imm_b:08X}"
    )
    assert ((imm_b >> 12) & 0x1) == 0x1, (
        f"imm_b(12) expected 0x1, observed 0x{(imm_b >> 12) & 0x1:X} "
        f"with imm_b=0x{imm_b:08X}"
    )
    assert ((imm_b >> 11) & 0x1) == ((instr_val >> 7) & 0x1), (
        f"imm_b(11) expected instr(7)=0x{(instr_val >> 7) & 0x1:X}, "
        f"observed 0x{(imm_b >> 11) & 0x1:X} with imm_b=0x{imm_b:08X}"
    )
    assert ((imm_b >> 5) & 0x3F) == ((instr_val >> 25) & 0x3F), (
        f"imm_b(10:5) expected instr(30:25)=0x{(instr_val >> 25) & 0x3F:02X}, "
        f"observed 0x{(imm_b >> 5) & 0x3F:02X} with imm_b=0x{imm_b:08X}"
    )
    assert ((imm_b >> 1) & 0xF) == ((instr_val >> 8) & 0xF), (
        f"imm_b(4:1) expected instr(11:8)=0x{(instr_val >> 8) & 0xF:X}, "
        f"observed 0x{(imm_b >> 1) & 0xF:X} with imm_b=0x{imm_b:08X}"
    )
    assert (imm_b & 0x1) == 0x0, (
        f"imm_b(0) expected 0x0, observed 0x{imm_b & 0x1:X} "
        f"with imm_b=0x{imm_b:08X}"
    )
    assert (imm_b >> 13) == 0x7FFFF, (
        f"imm_b(31:13) expected sign extension 0x7FFFF, "
        f"observed 0x{imm_b >> 13:05X} with imm_b=0x{imm_b:08X}"
    )

import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


def _single_assembled_word(program):
    words = list(program.values())
    assert len(words) == 1, f"expected one assembled instruction, got {len(words)}"
    return int(words[0]) & 0xFFFFFFFF


def _expected_imm_s(instr_word):
    # S-type mapping: imm_s(11:5)=instr(31:25), imm_s(4:0)=instr(11:7),
    # imm_s(31:12)=sign extension of instr(31).
    upper = (instr_word >> 25) & 0x7F
    lower = (instr_word >> 7) & 0x1F
    sign = (instr_word >> 31) & 0x1
    imm = (upper << 5) | lower
    if sign:
        imm |= 0xFFFFF000
    return imm & 0xFFFFFFFF


@cocotb.test()
async def s_type_imm_s_split_fields_public_witness(dut):
    # Legal S-type store with positive 12-bit immediate 1354 = 0x54A.
    # This gives instr(31)=0, instr(31:25)=0101010, instr(11:7)=01010:
    # distinct non-zero S-type fields with a zero sign bit.
    program = assemble_rv32i("sw x5, 1354(x6)")
    instr_word = _single_assembled_word(program)

    # Precondition for this case: the S-type sign bit instr(31) is zero.
    assert ((instr_word >> 31) & 0x1) == 0, (
        f"instr(31) expected 0, observed {(instr_word >> 31) & 0x1}"
    )

    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    expected_imm_s = _expected_imm_s(instr_word)
    observed_imm_s = int(dut.imm_s.value)
    assert observed_imm_s == expected_imm_s, (
        f"imm_s expected 0x{expected_imm_s:08X}, observed 0x{observed_imm_s:08X}"
    )
    assert (observed_imm_s >> 12) == 0, (
        f"imm_s(31:12) expected 0x00000, observed 0x{(observed_imm_s >> 12):05X}"
    )

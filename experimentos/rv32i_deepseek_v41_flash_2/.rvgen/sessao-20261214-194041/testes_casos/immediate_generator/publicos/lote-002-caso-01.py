import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_s_s_type_field_routing(dut):
    """Combinational: imm_s routes S-type fields and sign-extends from instr(31)."""
    # Legal RV32I S-type store with a negative immediate that has non-zero
    # bits in both the upper field instr(31:25) and the lower field instr(11:7).
    program = assemble_rv32i("sw x1, -4(x2)")
    word = program[0]

    # Sanity: the assembled word must be a legal S-type store (opcode 0x23).
    opcode = word & 0x7F
    assert opcode == 0x23, (
        f"expected S-type store opcode 0x23, observed 0x{opcode:02X}"
    )

    # Extract the S-type immediate fields from the instruction word.
    upper = (word >> 25) & 0x7F   # instr(31:25)
    lower = (word >> 7) & 0x1F    # instr(11:7)
    imm12 = (upper << 5) | lower

    # The stimulus must exercise a negative S-immediate with non-zero bits
    # in both the upper and lower source fields.
    assert (imm12 & 0x800) != 0, (
        f"expected negative S-immediate, observed 0x{imm12:03X}"
    )
    assert upper != 0, "expected non-zero upper S-immediate field"
    assert lower != 0, "expected non-zero lower S-immediate field"

    # Reference model: sign-extend the 12-bit S-immediate from bit 11.
    if imm12 & 0x800:
        expected = imm12 | 0xFFFFF000
    else:
        expected = imm12

    dut.instr.value = word
    await Timer(1, unit="ns")

    observed = int(dut.imm_s.value)
    assert observed == expected, (
        f"expected imm_s = 0x{expected:08X} for instr = 0x{word:08X}, "
        f"observed 0x{observed:08X}"
    )

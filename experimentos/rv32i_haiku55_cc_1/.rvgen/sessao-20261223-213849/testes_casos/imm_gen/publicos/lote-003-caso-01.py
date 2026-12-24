import cocotb
from cocotb.triggers import Timer

# imm_sel code for I-type ("000").
IMM_SEL_I_TYPE = 0x0

# Combinational settle time; no clock edge is used by imm_gen.
SETTLE_TIME_NS = 1

# RV32I OP-IMM opcode and ADDI funct3.
_OPCODE_OP_IMM = 0x13
_FUNCT3_ADDI = 0x0


def _parse_reg(token: str) -> int:
    """Parse a register operand of the form xN with 0 <= N <= 31."""
    token = token.strip()
    assert token.startswith("x"), f"register operand must be xN, got {token!r}"
    index = int(token[1:])
    assert 0 <= index <= 31, f"register index out of range: {token!r}"
    return index


def assemble_rv32i(source: str) -> int:
    """Assemble one legal RV32I instruction of the form 'addi xd, xs, imm'."""
    mnemonic, _, operands = source.strip().partition(" ")
    assert mnemonic.lower() == "addi", f"unsupported mnemonic: {mnemonic!r}"
    rd_text, rs1_text, imm_text = operands.split(",")
    rd = _parse_reg(rd_text)
    rs1 = _parse_reg(rs1_text)
    imm = int(imm_text.strip(), 0)
    assert -2048 <= imm <= 2047, f"addi immediate out of 12-bit range: {imm}"
    return (
        ((imm & 0xFFF) << 20)
        | (rs1 << 15)
        | (_FUNCT3_ADDI << 12)
        | (rd << 7)
        | _OPCODE_OP_IMM
    )


@cocotb.test()
async def test_imm_gen_i_type_lowest_bit_mapping(dut):
    """I-type: instr[20] maps to imm[0]; every other imm bit is zero."""
    # Initialize all inputs to a known legal state before the first read.
    # addi x0, x0, 0 has an all-zero I-field and selects I-type.
    dut.instr.value = assemble_rv32i("addi x0, x0, 0")
    dut.imm_sel.value = IMM_SEL_I_TYPE
    await Timer(SETTLE_TIME_NS, unit="ns")

    # Focal stimulus: the only set bit in the I-field is instr[20].
    # addi x0, x0, 1 is legal; its opcode bits lie outside the I-field.
    focal_instr = assemble_rv32i("addi x0, x0, 1")
    i_field = (focal_instr >> 20) & 0xFFF
    assert i_field == 0x001, (
        f"stimulus precondition: I-field must be 0x001, got {hex(i_field)}"
    )
    assert ((focal_instr >> 20) & 0x1) == 0x1, (
        f"stimulus precondition: instr[20] must be set in {hex(focal_instr)}"
    )

    dut.instr.value = focal_instr
    dut.imm_sel.value = IMM_SEL_I_TYPE

    # Combinational read without a clock edge.
    await Timer(SETTLE_TIME_NS, unit="ns")

    observed = int(dut.imm.value)

    # Public observation 1: imm is exactly the value with only bit 0 set.
    assert observed == 0x00000001, (
        f"I-type instr[20] -> imm[0]: expected 0x00000001, got {hex(observed)}"
    )

    # Public observation 2: no upper bits are set, so no sign replication.
    assert (observed & 0x1) == 0x1, (
        f"I-type instr[20] -> imm[0]: bit 0 must be set, got {hex(observed)}"
    )
    assert (observed & 0xFFFFFFFE) == 0x00000000, (
        f"I-type instr[20] -> imm[0]: bits 31:1 must be zero, got {hex(observed)}"
    )

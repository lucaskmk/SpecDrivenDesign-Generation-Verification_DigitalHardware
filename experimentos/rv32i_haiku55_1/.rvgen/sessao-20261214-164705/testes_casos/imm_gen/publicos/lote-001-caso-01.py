import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i

MASK32 = 0xFFFFFFFF


def _bit(value, k):
    """Return bit k of value (instr[k] in RV32I numbering) as 0 or 1."""
    return (value >> k) & 1


def _sign_fill(value, boundary, sign_bit):
    """Set every output bit above `boundary` to sign_bit (sign extension)."""
    if sign_bit:
        value |= MASK32 & ~((1 << (boundary + 1)) - 1)
    return value & MASK32


def expected_immediates(instr):
    """Independent bit-position oracle for imm_gen.

    Returns (imm_i, imm_s, imm_b, imm_u, imm_j) as 32-bit integers.
    """
    sign = _bit(instr, 31)

    # I: imm[11:0] = instr[31:20]
    imm_i = sum(_bit(instr, 20 + k) << k for k in range(12))
    imm_i = _sign_fill(imm_i, 11, sign)

    # S: imm[4:0] = instr[11:7], imm[11:5] = instr[31:25]
    imm_s = sum(_bit(instr, 7 + k) << k for k in range(5))
    imm_s |= sum(_bit(instr, 25 + k) << (5 + k) for k in range(7))
    imm_s = _sign_fill(imm_s, 11, sign)

    # B: imm[0]=0, imm[4:1]=instr[11:8], imm[10:5]=instr[30:25],
    #    imm[11]=instr[7], imm[12]=instr[31]
    imm_b = sum(_bit(instr, 8 + k) << (1 + k) for k in range(4))
    imm_b |= sum(_bit(instr, 25 + k) << (5 + k) for k in range(6))
    imm_b |= _bit(instr, 7) << 11
    imm_b |= sign << 12
    imm_b = _sign_fill(imm_b, 12, sign)

    # U: imm[31:12] = instr[31:12], imm[11:0] = 0
    imm_u = instr & 0xFFFFF000

    # J: imm[0]=0, imm[10:1]=instr[30:21], imm[11]=instr[20],
    #    imm[19:12]=instr[19:12], imm[20]=instr[31]
    imm_j = sum(_bit(instr, 21 + k) << (1 + k) for k in range(10))
    imm_j |= _bit(instr, 20) << 11
    imm_j |= sum(_bit(instr, 12 + k) << (12 + k) for k in range(8))
    imm_j |= sign << 20
    imm_j = _sign_fill(imm_j, 20, sign)

    return imm_i, imm_s, imm_b, imm_u, imm_j


@cocotb.test()
async def test_imm_gen_i_routing_single_non_sign_bit(dut):
    """Single non-sign I-field bit instr[20] routes to imm_i bit 0 only.

    The instruction word comes from assembling legal RV32I source. Its
    I-field (instr[31:20]) is 0x001, so instr[20] is the only set I-field
    bit and instr[31] is zero. The DUT is combinational: drive, wait,
    read all five outputs through the declared ports, compare to the oracle.
    """
    program = assemble_rv32i('addi x1, x0, 1')
    pc = 0
    instr = program[pc]

    # Confirm the stimulus has the focal shape before using it.
    assert _bit(instr, 31) == 0, (
        f"instr sign bit: expected 0x0, observed 0x{_bit(instr, 31):X}"
    )
    i_field = (instr >> 20) & 0xFFF
    assert i_field == 0x001, (
        f"I-field instr[31:20]: expected 0x001, observed 0x{i_field:03X}"
    )

    dut.instr.value = instr
    await Timer(1, unit="ns")

    observed_i = int(dut.imm_i.value)
    observed_s = int(dut.imm_s.value)
    observed_b = int(dut.imm_b.value)
    observed_u = int(dut.imm_u.value)
    observed_j = int(dut.imm_j.value)

    exp_i, exp_s, exp_b, exp_u, exp_j = expected_immediates(instr)

    # Focal check: only imm_i bit 0 set, no sign-copy bits above it.
    assert exp_i == 0x00000001, (
        f"oracle imm_i for instr=0x{instr:08X}: expected 0x00000001, got 0x{exp_i:08X}"
    )
    assert observed_i == exp_i, (
        f"imm_i for instr=0x{instr:08X}: expected 0x{exp_i:08X}, observed 0x{observed_i:08X}"
    )

    # The other four immediates must match the oracle for the same word.
    assert observed_s == exp_s, (
        f"imm_s for instr=0x{instr:08X}: expected 0x{exp_s:08X}, observed 0x{observed_s:08X}"
    )
    assert observed_b == exp_b, (
        f"imm_b for instr=0x{instr:08X}: expected 0x{exp_b:08X}, observed 0x{observed_b:08X}"
    )
    assert observed_u == exp_u, (
        f"imm_u for instr=0x{instr:08X}: expected 0x{exp_u:08X}, observed 0x{observed_u:08X}"
    )
    assert observed_j == exp_j, (
        f"imm_j for instr=0x{instr:08X}: expected 0x{exp_j:08X}, observed 0x{observed_j:08X}"
    )

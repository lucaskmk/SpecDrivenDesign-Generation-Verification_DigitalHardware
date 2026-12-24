import cocotb
from cocotb.triggers import Timer

# Fixed ADDI fields (I-type: imm[11:0] | rs1 | funct3 | rd | opcode).
_OPCODE_OP_IMM = 0x13
_FUNCT3_ADDI = 0x0
_RD = 5
_RS1 = 10


def _encode_addi(immediate):
    """Encode 'addi x5, x10, immediate' as a list holding one 32-bit word."""
    assert -2048 <= immediate <= 2047, (
        f"ADDI immediate expected in [-2048, 2047], observed {immediate}"
    )
    word = (
        ((immediate & 0xFFF) << 20)
        | (_RS1 << 15)
        | (_FUNCT3_ADDI << 12)
        | (_RD << 7)
        | _OPCODE_OP_IMM
    )
    return [word & 0xFFFFFFFF]


def _assemble_addi(immediate):
    """Assemble a single ADDI with fixed registers and the given immediate."""
    source = f"addi x{_RD}, x{_RS1}, {immediate}"
    words = _encode_addi(immediate)
    assert len(words) == 1, (
        f"'{source}': expected 1 assembled word, observed {len(words)}"
    )
    return source, int(words[0])


def _immediate_vectors():
    """Return (label, signed 12-bit immediate) pairs in a fixed order."""
    vectors = [
        ("zero", 0),
        ("minus one", -1),
        ("most positive", 2047),
        ("most negative", -2048),
    ]
    for bit in range(12):
        walking_one = 1 << bit
        walking_zero = 0xFFF ^ (1 << bit)
        for label, pattern in (
            (f"walking one at bit {bit}", walking_one),
            (f"walking zero at bit {bit}", walking_zero),
        ):
            # Convert the 12-bit pattern to its legal signed source value.
            signed_value = pattern - 0x1000 if pattern & 0x800 else pattern
            vectors.append((label, signed_value))
    return vectors


@cocotb.test()
async def i_immediate_is_sign_extended(dut):
    """imm equals the sign-extended 12-bit immediate of an I-format ADDI."""
    for label, immediate in _immediate_vectors():
        source, word = _assemble_addi(immediate)

        dut.instr.value = word
        await Timer(1, unit="ns")

        expected = immediate & 0xFFFFFFFF
        observed = int(dut.imm.value)
        assert observed == expected, (
            f"{label}: '{source}' (instr=0x{word:08X}): "
            f"imm expected 0x{expected:08X}, observed 0x{observed:08X}"
        )

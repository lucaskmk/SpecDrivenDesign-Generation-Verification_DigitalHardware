import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ModuleNotFoundError:
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


# Positive multiple of 16: immediate bits 8, 6 and 4 set, bits 7 and 5 clear.
STACK_ADJUSTMENT = 0x150

# c.addi16sp x2, 0x150 (0x6171) in the lower half and
# c.mv x10, x11 (0x852E) in the upper half.
EXPECTED_FETCH_WORD = 0x852E6171


def first_fetch_word(program):
    """Return the 32-bit little-endian fetch word at address 0."""
    if isinstance(program, (bytes, bytearray)):
        return int.from_bytes(program[0:4], "little")

    if hasattr(program, "items"):
        # Mapping of byte address -> instruction encoding. Iterating over it
        # directly would yield the addresses, so build a byte image instead.
        image = {}
        for address, encoding in program.items():
            base = int(address)
            value = int(encoding)
            is_word = value > 0xFFFF or (value & 0x3) == 0x3
            size = 4 if is_word else 2
            for offset in range(size):
                image[base + offset] = (value >> (8 * offset)) & 0xFF
        missing = [address for address in range(4) if address not in image]
        assert not missing, (
            f"stimulus: expected program bytes at addresses 0 to 3, "
            f"observed missing addresses {missing}"
        )
        return int.from_bytes(bytes(image[i] for i in range(4)), "little")

    units = [int(unit) for unit in program]
    # The upper half of this program's first word is nonzero, so a first unit
    # that fits in 16 bits means that the assembler returned halfwords.
    if units[0] <= 0xFFFF:
        return (units[0] | (units[1] << 16)) & 0xFFFFFFFF
    return units[0] & 0xFFFFFFFF


def decode_i_immediate(instruction):
    """Decode the signed immediate using the standard I-type layout."""
    immediate = (instruction >> 20) & 0xFFF
    return immediate - 0x1000 if immediate & 0x800 else immediate


@cocotb.test()
async def c_addi16sp_permuted_positive_immediate(dut):
    """C.ADDI16SP immediate bits are reassembled into the I-type immediate."""
    source = f"""
        c.addi16sp x2, {STACK_ADJUSTMENT}
        c.mv x10, x11
    """
    fetch_word = first_fetch_word(assemble_rv32imfcb_zicond_zicsr(source))

    # Stimulus guards: the fetch word holds the intended encodings, both halves
    # are compressed, and a contiguous copy of the encoded immediate bits would
    # not give the source-level value.
    assert fetch_word == EXPECTED_FETCH_WORD, (
        f"stimulus: expected fetch word 0x{EXPECTED_FETCH_WORD:08X}, "
        f"observed 0x{fetch_word:08X}"
    )
    assert fetch_word & 0x3 != 0x3 and (fetch_word >> 16) & 0x3 != 0x3, (
        f"stimulus: expected two compressed instructions, "
        f"observed fetch word 0x{fetch_word:08X}"
    )
    contiguous_copy = ((fetch_word >> 2) & 0x1F) << 4
    assert contiguous_copy != STACK_ADJUSTMENT, (
        f"stimulus: contiguous copy 0x{contiguous_copy:03X} must differ from "
        f"the stack adjustment 0x{STACK_ADJUSTMENT:03X}"
    )

    dut.instr_in.value = fetch_word & 0xFFFFFFFF
    await Timer(1, unit="ns")

    # Support: the stimulus was accepted as a legal compressed instruction.
    is_compressed = int(dut.is_compressed.value)
    assert is_compressed == 1, (
        f"is_compressed for instr_in=0x{fetch_word:08X}: "
        f"expected 1, observed {is_compressed}"
    )
    illegal_c = int(dut.illegal_c.value)
    assert illegal_c == 0, (
        f"illegal_c for instr_in=0x{fetch_word:08X}: "
        f"expected 0, observed {illegal_c}"
    )

    # Support: the immediate belongs to addi x2, x2 (all non-immediate fields).
    instruction = int(dut.instr_out.value)
    expected_fields = (0x2 << 15) | (0x0 << 12) | (0x2 << 7) | 0x13
    observed_fields = instruction & 0x000FFFFF
    assert observed_fields == expected_fields, (
        f"rs1/funct3/rd/opcode for instr_in=0x{fetch_word:08X}: "
        f"expected 0x{expected_fields:05X}, observed 0x{observed_fields:05X}"
    )

    # Focal check: permuted immediate bits are placed at their proper weights.
    observed_immediate = decode_i_immediate(instruction)
    assert observed_immediate == STACK_ADJUSTMENT, (
        f"I-type immediate for instr_in=0x{fetch_word:08X}: "
        f"expected 0x{STACK_ADJUSTMENT:08X}, "
        f"observed 0x{observed_immediate & 0xFFFFFFFF:08X} "
        f"(instr_out=0x{instruction:08X})"
    )

import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:  # the helper may be exposed as a top-level module
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


# Legal 32-bit RV32I register-register instruction with distinct non-zero
# registers. It has no compressed form (C.SUB needs rd == rs1 in x8..x15).
SOURCE = "sub x5, x6, x7"
EXPECTED_WORD = 0x407302B3


def _first_word(assembled):
    """Normalize the assembler result to the first 32-bit instruction word."""
    if isinstance(assembled, int):
        return assembled & 0xFFFFFFFF
    if isinstance(assembled, (bytes, bytearray)):
        return int.from_bytes(bytes(assembled[:4]), "little")
    if isinstance(assembled, dict):
        for key in ("words", "program", "code", "text", "rom"):
            if key in assembled:
                return _first_word(assembled[key])
        return _first_word(assembled[min(assembled.keys())])
    items = list(assembled)
    assert len(items) > 0, "assembler returned an empty program for '%s'" % SOURCE
    if len(items) >= 4 and all(isinstance(i, int) and 0 <= i <= 0xFF for i in items):
        return int.from_bytes(bytes(items[:4]), "little")
    return _first_word(items[0])


@cocotb.test()
async def test_32bit_instruction_pass_through(dut):
    """A 32-bit instruction (instr_in(1:0) = 0x3) passes through unchanged."""
    word = _first_word(assemble_rv32imfcb_zicond_zicsr(SOURCE))

    # Stimulus sanity checks (not DUT checks).
    assert word == EXPECTED_WORD, (
        "assembled '%s': expected 0x%08X, observed 0x%08X"
        % (SOURCE, EXPECTED_WORD, word)
    )
    assert (word & 0x3) == 0x3, (
        "stimulus length bits: expected 0x3, observed 0x%X" % (word & 0x3)
    )
    upper = (word >> 16) & 0xFFFF
    lower = word & 0xFFFF
    assert upper != 0x0000 and upper != lower, (
        "stimulus halves must be non-zero and distinct: upper=0x%04X, lower=0x%04X"
        % (upper, lower)
    )

    # Drive the only input port and let the combinational logic settle.
    dut.instr_in.value = word
    await Timer(1, unit="ns")

    assert dut.instr_out.value.is_resolvable, (
        "instr_out for instr_in=0x%08X: expected 0x%08X, observed unresolved value %s"
        % (word, word, str(dut.instr_out.value))
    )
    assert dut.is_compressed.value.is_resolvable, (
        "is_compressed for instr_in=0x%08X: expected 0x0, observed unresolved value %s"
        % (word, str(dut.is_compressed.value))
    )
    assert dut.illegal.value.is_resolvable, (
        "illegal for instr_in=0x%08X: expected 0x0, observed unresolved value %s"
        % (word, str(dut.illegal.value))
    )

    observed_out = int(dut.instr_out.value)
    observed_compressed = int(dut.is_compressed.value)
    observed_illegal = int(dut.illegal.value)

    assert (observed_out & 0xFFFF) == lower, (
        "instr_out(15:0) for instr_in=0x%08X: expected 0x%04X, observed 0x%04X"
        % (word, lower, observed_out & 0xFFFF)
    )
    assert ((observed_out >> 16) & 0xFFFF) == upper, (
        "instr_out(31:16) for instr_in=0x%08X: expected 0x%04X, observed 0x%04X"
        % (word, upper, (observed_out >> 16) & 0xFFFF)
    )
    assert observed_out == word, (
        "instr_out for instr_in=0x%08X: expected 0x%08X, observed 0x%08X"
        % (word, word, observed_out)
    )
    assert observed_compressed == 0, (
        "is_compressed for instr_in=0x%08X: expected 0x0, observed 0x%X"
        % (word, observed_compressed)
    )
    assert observed_illegal == 0, (
        "illegal for instr_in=0x%08X: expected 0x0, observed 0x%X"
        % (word, observed_illegal)
    )

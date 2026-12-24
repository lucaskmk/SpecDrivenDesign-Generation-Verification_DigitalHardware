import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


def _resolved_int(signal, name):
    """Return the integer value of a port after checking every bit is 0 or 1."""
    text = str(signal.value)
    assert all(ch in "01" for ch in text), (
        f"{name}: expected a fully resolved 0/1 value, observed '{text}'"
    )
    return int(signal.value)


@cocotb.test()
async def test_decoder_raw_field_slicing_distinguishable(dut):
    """OR x20, x3, x12: rs1_addr, rs2_addr, rd_addr and funct3 are the raw, unswapped fields."""
    # Pairwise distinct, non-zero, non-palindromic register indices.
    expected_rs1 = 0x03
    expected_rs2 = 0x0C
    expected_rd = 0x14
    expected_funct3 = 0x6  # OR

    program = assemble_rv32i("or x20, x3, x12")
    instr_word = program[0] & 0xFFFFFFFF

    # The only input port of the entity is `instr`; no clock or reset exists.
    dut.instr.value = instr_word

    # Purely combinational: wait a non-zero simulation time before sampling.
    await Timer(1, unit="ns")

    observed_rs1 = _resolved_int(dut.rs1_addr, "rs1_addr")
    observed_rs2 = _resolved_int(dut.rs2_addr, "rs2_addr")
    observed_rd = _resolved_int(dut.rd_addr, "rd_addr")
    observed_funct3 = _resolved_int(dut.funct3, "funct3")

    assert observed_rs1 == expected_rs1, (
        f"rs1_addr for 'or x20, x3, x12' (instr 0x{instr_word:08X}): "
        f"expected 0x{expected_rs1:02X}, observed 0x{observed_rs1:02X}"
    )
    assert observed_rs2 == expected_rs2, (
        f"rs2_addr for 'or x20, x3, x12' (instr 0x{instr_word:08X}): "
        f"expected 0x{expected_rs2:02X}, observed 0x{observed_rs2:02X}"
    )
    assert observed_rd == expected_rd, (
        f"rd_addr for 'or x20, x3, x12' (instr 0x{instr_word:08X}): "
        f"expected 0x{expected_rd:02X}, observed 0x{observed_rd:02X}"
    )
    assert observed_funct3 == expected_funct3, (
        f"funct3 for 'or x20, x3, x12' (instr 0x{instr_word:08X}): "
        f"expected 0x{expected_funct3:X}, observed 0x{observed_funct3:X}"
    )

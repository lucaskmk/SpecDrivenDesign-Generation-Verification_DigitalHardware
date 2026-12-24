import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


def first_fetch_word(source):
    """Assemble source and return the 32-bit fetch word at address 0."""
    program = assemble_rv32imfcb_zicond_zicsr(source)
    if isinstance(program, (bytes, bytearray)):
        return int.from_bytes(program[0:4], "little")
    return int(program[0]) & 0xFFFFFFFF


@cocotb.test()
async def c_andi_3bit_register_field_maps_to_x11(dut):
    """The 3-bit register field of C.ANDI x11 expands to register number 11."""
    # x11 has the 3-bit field 0x3. A missing 01 prefix would select x3 and a
    # bit-reversed field would select x14, so both faults are visible.
    expected_reg = 11
    source = "\n".join(
        [
            f"c.andi x{expected_reg}, 5",
            "c.li x13, 1",
        ]
    )
    fetch_word = first_fetch_word(source)

    # Stimulus sanity: two compressed instructions share the fetch word.
    assert (fetch_word & 0x3) != 0x3, (
        f"stimulus 0x{fetch_word:08X}: expected a compressed instruction "
        f"in the lower half"
    )
    assert (fetch_word >> 16) != 0, (
        f"stimulus 0x{fetch_word:08X}: expected a nonzero following "
        f"instruction in the upper half"
    )

    dut.instr_in.value = fetch_word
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

    # Focal: both register fields carry the full 5-bit register number.
    instr_out = int(dut.instr_out.value)
    observed_rd = (instr_out >> 7) & 0x1F
    observed_rs1 = (instr_out >> 15) & 0x1F

    assert observed_rd == expected_reg, (
        f"rd field of instr_out=0x{instr_out:08X} for "
        f"instr_in=0x{fetch_word:08X}: "
        f"expected 0x{expected_reg:02X}, observed 0x{observed_rd:02X}"
    )
    assert observed_rs1 == expected_reg, (
        f"rs1 field of instr_out=0x{instr_out:08X} for "
        f"instr_in=0x{fetch_word:08X}: "
        f"expected 0x{expected_reg:02X}, observed 0x{observed_rs1:02X}"
    )

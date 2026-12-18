import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _assemble_single(asm_source: str) -> int:
    """Assemble one 32-bit instruction into a 32-bit integer word."""
    encoded = assemble_rv32imfcb_zicond_zicsr(asm_source)
    if isinstance(encoded, (bytes, bytearray)):
        assert len(encoded) == 4, (
            f"Expected 4 assembled bytes for single 32-bit instruction, got {len(encoded)}"
        )
        return int.from_bytes(encoded, "little")
    if isinstance(encoded, dict):
        assert 0 in encoded, "Expected instruction at byte address 0x00000000"
        return int(encoded[0]) & 0xFFFFFFFF
    assert len(encoded) == 1, (
        f"Expected 1 assembled 32-bit word, got {len(encoded)}"
    )
    return int(encoded[0]) & 0xFFFFFFFF


@cocotb.test()
async def test_rvc_decompressor_uncompressed_passthrough(dut):
    """Verify uncompressed 32-bit RV32I pass-through with is_compressed=0 and illegal_c=0."""
    expected_instr = _assemble_single("lui x21, 0x5A3C9")

    dut.instr_raw.value = expected_instr
    await Timer(1, unit="ns")

    obs_instr_32 = int(dut.instr_32.value)
    obs_is_compressed = int(dut.is_compressed.value)
    obs_illegal_c = int(dut.illegal_c.value)

    assert obs_is_compressed == 0, (
        f"Expected is_compressed=0 for 32-bit instruction 0x{expected_instr:08X}, "
        f"got is_compressed={obs_is_compressed}"
    )
    assert obs_illegal_c == 0, (
        f"Expected illegal_c=0 for 32-bit instruction 0x{expected_instr:08X}, "
        f"got illegal_c={obs_illegal_c}"
    )
    assert obs_instr_32 == expected_instr, (
        f"Expected bit-for-bit pass-through instr_32=0x{expected_instr:08X}, "
        f"got instr_32=0x{obs_instr_32:08X}"
    )

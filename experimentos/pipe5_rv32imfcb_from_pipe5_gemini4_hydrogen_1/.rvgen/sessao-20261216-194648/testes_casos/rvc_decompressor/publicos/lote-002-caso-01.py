import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _assemble_first_encoding(asm_src: str) -> int:
    encoded = assemble_rv32imfcb_zicond_zicsr(asm_src)
    if isinstance(encoded, (bytes, bytearray)):
        if not encoded:
            raise AssertionError(f"Assembler returned empty bytes for: {asm_src!r}")
        return int.from_bytes(encoded, byteorder="little")
    if isinstance(encoded, (list, tuple)):
        if not encoded:
            raise AssertionError(f"Assembler returned empty sequence for: {asm_src!r}")
        first = encoded[0]
        if isinstance(first, int):
            return first
        if isinstance(first, (bytes, bytearray)):
            return int.from_bytes(first, byteorder="little")
    if isinstance(encoded, dict) and 0 in encoded:
        return int(encoded[0])
    raise AssertionError(
        f"Unsupported assembler output type {type(encoded).__name__} for: {asm_src!r}"
    )


@cocotb.test()
async def test_rvc_decompressor_upper_halfword_isolation(dut):
    """Verify non-zero upper halfword bits are ignored when expanding a legal Q1 C.ADDI."""
    mask16 = (1 << 16) - 1
    mask32 = (1 << 32) - 1

    lower_c = _assemble_first_encoding("c.addi x10, 1") & mask16
    upper_c = _assemble_first_encoding("c.addi x11, 2") & mask16
    expected_instr_32 = _assemble_first_encoding("addi x10, x10, 1") & mask32

    assert upper_c != 0, "Support upper compressed instruction must be non-zero"
    assert upper_c != lower_c, "Support upper compressed instruction must be distinct from lower"

    dut.instr_raw.value = (upper_c << 16) | lower_c
    await Timer(1, unit="ns")

    obs_instr_32 = int(dut.instr_32.value)
    obs_is_compressed = int(dut.is_compressed.value)
    obs_illegal_c = int(dut.illegal_c.value)

    assert obs_is_compressed == 1, (
        f"Expected is_compressed=1 for compressed lower halfword, got {obs_is_compressed}"
    )
    assert obs_illegal_c == 0, (
        f"Expected illegal_c=0 for legal Q1 C.ADDI with non-zero upper halfword, got {obs_illegal_c}"
    )
    assert obs_instr_32 == expected_instr_32, (
        f"Expected instr_32=0x{expected_instr_32:08X} from lower C.ADDI alone, "
        f"got 0x{obs_instr_32:08X}"
    )

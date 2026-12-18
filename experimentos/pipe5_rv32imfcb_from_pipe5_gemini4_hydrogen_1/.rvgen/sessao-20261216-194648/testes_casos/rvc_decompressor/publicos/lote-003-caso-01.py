import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _extract_word(result) -> int:
    if isinstance(result, tuple) and len(result) > 0:
        result = result[0]
    if isinstance(result, int):
        return result
    if isinstance(result, (bytes, bytearray)):
        return int.from_bytes(result, "little")
    if isinstance(result, dict):
        if len(result) >= 2 and 0 in result and all(isinstance(v, int) and 0 <= v <= 0xFF for v in result.values()):
            val = 0
            for idx in range(min(4, len(result))):
                if idx in result:
                    val |= (result[idx] & 0xFF) << (8 * idx)
            return val
        first_key = sorted(result.keys())[0]
        return int(result[first_key])
    if isinstance(result, list):
        if len(result) == 0:
            raise ValueError("Assembler returned an empty list")
        if len(result) == 1:
            return int(result[0])
        if all(isinstance(x, int) and 0 <= x <= 0xFF for x in result):
            return int.from_bytes(bytes(result[:4]), "little")
        if all(isinstance(x, int) and 0 <= x <= 0xFFFF for x in result):
            return (int(result[0]) & 0xFFFF) | ((int(result[1]) & 0xFFFF) << 16)
        return int(result[0])
    raise TypeError(f"Unsupported assembler return type: {type(result)!r}")


def _assemble_one(source: str) -> int:
    last_err = None
    for arg in (source, [source]):
        try:
            return _extract_word(assemble_rv32imfcb_zicond_zicsr(arg))
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Failed to assemble {source!r}: {last_err}") from last_err


@cocotb.test()
async def test_rvc_decompressor_c_addi_negative_imm_sign_ext(dut):
    """Verify Quadrant 1 C.ADDI with a negative 6-bit immediate sign-extends into canonical ADDI."""
    c_instr = None
    last_err = None
    for asm_src in ("c.addi x10, -19", "c.addi x10, x10, -19"):
        try:
            c_instr = _assemble_one(asm_src) & 0xFFFF
            break
        except Exception as exc:
            last_err = exc
    if c_instr is None:
        raise RuntimeError(f"Failed to assemble C.ADDI instruction: {last_err}") from last_err

    assert (c_instr & 0x3) != 0x3, (
        f"Expected compressed encoding with low two bits != 0x3, got 0x{c_instr:04X}"
    )

    expected_instr_32 = _assemble_one("addi x10, x10, -19") & 0xFFFFFFFF
    if (expected_instr_32 & 0x3) != 0x3:
        expected_instr_32 = _assemble_one(".option norvc\naddi x10, x10, -19") & 0xFFFFFFFF

    # Drive compressed C.ADDI in the lower halfword with the upper halfword zeroed (0x0000).
    dut.instr_raw.value = c_instr & 0x0000FFFF
    await Timer(1, unit="ns")

    obs_instr_32 = int(dut.instr_32.value)
    obs_is_compressed = int(dut.is_compressed.value)
    obs_illegal_c = int(dut.illegal_c.value)

    assert obs_is_compressed == 1, (
        f"Expected is_compressed=1 for C.ADDI (0x{c_instr:08X}), got {obs_is_compressed}"
    )
    assert obs_illegal_c == 0, (
        f"Expected illegal_c=0 for legal C.ADDI (0x{c_instr:08X}), got {obs_illegal_c}"
    )
    assert obs_instr_32 == expected_instr_32, (
        f"Expected instr_32=0x{expected_instr_32:08X} (sign-extended ADDI x10, x10, -19), "
        f"got 0x{obs_instr_32:08X}"
    )

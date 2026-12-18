import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _first_instruction(result):
    """Extract the first 16-bit instruction from common assembler result formats."""
    if isinstance(result, int):
        return result & 0xFFFF

    if isinstance(result, dict):
        preferred_keys = (
            "instructions",
            "instruction",
            "words",
            "word",
            "code",
            "machine_code",
            "machine",
            "encoding",
            "encoded",
            "bytes",
            "binary",
            "rom",
            "program",
            "data",
            "text",
            "hex",
        )
        for key in preferred_keys:
            if key in result:
                try:
                    return _first_instruction(result[key])
                except (TypeError, ValueError):
                    pass

        code_markers = (
            "instr", "word", "code", "machine", "encod",
            "byte", "binary", "rom", "program", "hex",
        )
        for key, value in result.items():
            if any(marker in str(key).lower() for marker in code_markers):
                try:
                    return _first_instruction(value)
                except (TypeError, ValueError):
                    pass

        metadata_keys = {
            "address", "addr", "offset", "size", "length", "format",
            "source", "assembly", "asm", "symbols", "labels", "entry",
        }
        for key, value in result.items():
            if str(key).lower() in metadata_keys:
                continue
            try:
                return _first_instruction(value)
            except (TypeError, ValueError):
                pass

        raise TypeError("assembler result dictionary has no recognized code field")

    if isinstance(result, (bytes, bytearray)):
        if len(result) < 2:
            raise ValueError("assembler returned fewer than two instruction bytes")
        return int.from_bytes(result[:2], byteorder="little")

    if isinstance(result, (list, tuple)):
        if not result:
            raise ValueError("assembler returned no instructions")
        if isinstance(result[0], int) and len(result) >= 2 and all(
            isinstance(value, int) and 0 <= value <= 0xFF for value in result[:2]
        ):
            return result[0] | (result[1] << 8)
        return _first_instruction(result[0])

    if isinstance(result, str):
        text = result.strip()
        if not text:
            raise ValueError("assembler returned an empty string")
        tokens = text.replace(",", " ").split()
        for token in tokens:
            candidate = token.replace("_", "")
            try:
                if candidate.lower().startswith("0x"):
                    return int(candidate, 16) & 0xFFFF
                if all(character in "0123456789abcdefABCDEF" for character in candidate):
                    return int(candidate, 16) & 0xFFFF
            except ValueError:
                continue
        raise ValueError(f"assembler returned no hexadecimal instruction in {result!r}")

    raise TypeError(f"unsupported assembler result type: {type(result).__name__}")


@cocotb.test()
async def test_legal_c_nop_expansion(dut):
    assembled = assemble_rv32imfcb_zicond_zicsr("c.nop\n")
    compressed_instruction = _first_instruction(assembled)
    assert 0 <= compressed_instruction <= 0xFFFF, (
        f"expected a 16-bit assembled instruction, observed {compressed_instruction:#x}"
    )

    upper_half = 0xA5C3
    dut.instr_data.value = (
        ((upper_half & 0xFFFF) << 16) | (compressed_instruction & 0xFFFF)
    ) & 0xFFFFFFFF
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_canonical.value),
        int(dut.instr_raw.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (0x00000013, compressed_instruction, 1, 0)
    assert observed == expected, f"expected {expected}, observed {observed}"

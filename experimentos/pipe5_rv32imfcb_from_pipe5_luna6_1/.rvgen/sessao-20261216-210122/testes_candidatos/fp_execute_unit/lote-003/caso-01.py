import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _instruction_word(assembled):
    """Return the first instruction word from common assembler output formats."""
    if isinstance(assembled, int):
        return assembled & 0xFFFFFFFF

    if isinstance(assembled, str):
        text = assembled.strip().replace("0x", "")
        return int(text.split()[0], 16) & 0xFFFFFFFF

    if isinstance(assembled, (bytes, bytearray, memoryview)):
        if len(assembled) < 4:
            raise AssertionError("Assembler returned fewer than 4 instruction bytes")
        return int.from_bytes(assembled[:4], byteorder="little") & 0xFFFFFFFF

    if isinstance(assembled, dict):
        # Prefer fields that conventionally contain encoded instructions.
        preferred_keys = (
            "instruction_word",
            "instruction",
            "instr",
            "word",
            "encoding",
            "machine_code",
            "machinecode",
            "code",
            "words",
            "bytes",
            "binary",
            "hex",
            "instructions",
            "program",
            "text",
        )
        normalized = {
            str(key).lower().replace("-", "_"): value
            for key, value in assembled.items()
        }
        for key in preferred_keys:
            if key in normalized:
                try:
                    return _instruction_word(normalized[key])
                except (TypeError, ValueError, AssertionError, IndexError):
                    pass

        # Some assembler results use an address-to-instruction mapping.
        for value in assembled.values():
            try:
                return _instruction_word(value)
            except (TypeError, ValueError, AssertionError, IndexError):
                continue
        raise AssertionError("Assembler returned a dict with no instruction encoding")

    if isinstance(assembled, (list, tuple)):
        if not assembled:
            raise AssertionError("Assembler returned no instruction")
        if len(assembled) >= 4 and all(
            isinstance(value, int) and 0 <= value <= 0xFF
            for value in assembled[:4]
        ):
            return int.from_bytes(bytes(assembled[:4]), byteorder="little")
        return _instruction_word(assembled[0])

    raise TypeError(f"Unsupported assembler output: {type(assembled)!r}")


@cocotb.test()
async def fmv_w_x_routes_integer_bits_to_fp_destination(dut):
    source = "fmv.w.x f13, x7"
    instr = _instruction_word(assemble_rv32imfcb_zicond_zicsr(source))

    dut.instr.value = instr & 0xFFFFFFFF
    dut.valid.value = 1
    dut.fs_enabled.value = 1
    dut.frm.value = 0
    dut.fs1_data.value = 0x13579BDF & 0xFFFFFFFF
    dut.fs2_data.value = 0x2468ACE0 & 0xFFFFFFFF
    dut.fs3_data.value = 0x0F1E2D3C & 0xFFFFFFFF
    dut.x_rs1_data.value = 0xA5C39E71 & 0xFFFFFFFF

    await Timer(1, unit="ns")

    observed = (
        int(dut.result.value),
        int(dut.writes_fp.value),
        int(dut.writes_x.value),
        int(dut.rd_addr.value),
        int(dut.flags.value),
        int(dut.flags_valid.value),
        int(dut.illegal.value),
    )
    expected = (0xA5C39E71, 1, 0, 13, 0, 0, 0)
    assert observed == expected, (
        f"FMV.W.X expected {expected}, observed {observed}"
    )

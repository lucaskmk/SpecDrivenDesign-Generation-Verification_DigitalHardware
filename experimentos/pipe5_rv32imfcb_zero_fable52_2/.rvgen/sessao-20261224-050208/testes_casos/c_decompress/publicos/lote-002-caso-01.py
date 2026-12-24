import importlib

import cocotb
from cocotb.triggers import Timer


ASSEMBLER_NAME = "assemble_rv32imfcb_zicond_zicsr"
ASSEMBLER_MODULES = (
    "rvgen.riscv_asm",
    "riscv_asm",
    "rvgen",
    "rvgen.asm",
    "rvgen.cocotb_helpers",
    "cocotb_helpers",
)

# Same compressed register-immediate add as the smoke witness, followed by a
# different legal instruction whose bytes fill the upper half of the window.
PROGRAM_SOURCE = "\n".join(
    [
        "c.addi x10, 1",
        "xori x11, x12, 0x55",
        "",
    ]
)

# Contract reference vector: C.ADDI x10, 1 (0x0505) -> addi x10, x10, 1.
SMOKE_COMPRESSED_WORD = 0x0505
CANONICAL_EXPANSION = 0x00150513


def _resolve_assembler():
    """Locate the project assembler helper without hand-encoding anything."""
    candidate = globals().get(ASSEMBLER_NAME)
    if callable(candidate):
        return candidate
    for module_name in ASSEMBLER_MODULES:
        try:
            module = importlib.import_module(module_name)
        except Exception:
            continue
        candidate = getattr(module, ASSEMBLER_NAME, None)
        if callable(candidate):
            return candidate
    raise ImportError(
        "could not locate %s in any of %s" % (ASSEMBLER_NAME, ", ".join(ASSEMBLER_MODULES))
    )


def _ints_to_bytes(values):
    """Convert a sequence of integers (bytes, parcels or words) to a byte image."""
    values = [int(v) for v in values]
    if len(values) >= 6 and all(0 <= v <= 0xFF for v in values):
        return bytes(values)
    image = bytearray()
    for v in values:
        if (v & 0x3) != 0x3 and 0 <= v <= 0xFFFF:
            image += v.to_bytes(2, "little")
        else:
            image += (v & 0xFFFFFFFF).to_bytes(4, "little")
    return bytes(image)


def _to_byte_image(assembled):
    """Normalize the assembler result to a little-endian byte image."""
    if isinstance(assembled, (bytes, bytearray, memoryview)):
        return bytes(assembled)
    if isinstance(assembled, dict):
        int_keys = sorted(k for k in assembled if isinstance(k, int))
        if int_keys:
            return _ints_to_bytes([assembled[k] for k in int_keys])
        for key in ("bytes", "image", "code", "words", "program", "text"):
            if key in assembled:
                return _to_byte_image(assembled[key])
        raise TypeError("unsupported assembler dictionary layout")
    if isinstance(assembled, (list, tuple)):
        if len(assembled) > 0 and all(isinstance(v, int) for v in assembled):
            return _ints_to_bytes(assembled)
        for item in assembled:
            if isinstance(item, (bytes, bytearray, memoryview, list, tuple, dict)):
                return _to_byte_image(item)
        raise TypeError("unsupported assembler sequence layout")
    for attr in ("bytes", "image", "code", "words", "program"):
        if hasattr(assembled, attr):
            return _to_byte_image(getattr(assembled, attr))
    raise TypeError("unsupported assembler result type: %r" % type(assembled))


def _is_resolved(value):
    """True when every bit of the sampled value is a plain 0 or 1."""
    text = str(value)
    return len(text) > 0 and all(ch in "01" for ch in text)


async def _present(dut, window):
    """Drive the fetch window combinationally and sample the three outputs."""
    dut.instr_in.value = window & 0xFFFFFFFF
    await Timer(1, unit="ns")

    raw_out = dut.instr_out.value
    raw_cmp = dut.is_compressed.value
    raw_ill = dut.illegal.value

    assert _is_resolved(raw_out), (
        "instr_in=0x%08X: expected fully resolved instr_out, observed %s"
        % (window, str(raw_out))
    )
    assert _is_resolved(raw_cmp), (
        "instr_in=0x%08X: expected resolved is_compressed, observed %s"
        % (window, str(raw_cmp))
    )
    assert _is_resolved(raw_ill), (
        "instr_in=0x%08X: expected resolved illegal, observed %s"
        % (window, str(raw_ill))
    )
    return int(raw_out), int(raw_cmp), int(raw_ill)


@cocotb.test()
async def test_compressed_upper_half_independence(dut):
    """A non-zero upper half must not change the outputs of a legal compressed word."""
    assemble = _resolve_assembler()
    image = _to_byte_image(assemble(PROGRAM_SOURCE))

    assert len(image) >= 4, (
        "assembled program too short: expected at least 0x4 bytes, observed 0x%X"
        % len(image)
    )

    # Fetch window at address 0: four consecutive little-endian bytes.
    full_window = int.from_bytes(image[0:4], "little")
    low_half = full_window & 0xFFFF
    upper_half = (full_window >> 16) & 0xFFFF

    # Stimulus sanity: same compressed instruction as the smoke witness and a
    # non-zero upper half that differs from the low half.
    assert low_half == SMOKE_COMPRESSED_WORD, (
        "assembled low half: expected 0x%04X (C.ADDI x10, 1), observed 0x%04X"
        % (SMOKE_COMPRESSED_WORD, low_half)
    )
    assert upper_half != 0x0000, (
        "upper half of fetch window: expected non-zero, observed 0x%04X" % upper_half
    )
    assert upper_half != low_half, (
        "upper half of fetch window: expected different from low half 0x%04X, "
        "observed 0x%04X" % (low_half, upper_half)
    )

    reference_window = low_half  # same compressed word, zero upper half

    # Support reference: zero upper half.
    ref_out, ref_cmp, ref_ill = await _present(dut, reference_window)
    assert (ref_out, ref_cmp, ref_ill) == (CANONICAL_EXPANSION, 1, 0), (
        "reference instr_in=0x%08X: expected (instr_out=0x%08X, is_compressed=0x1, "
        "illegal=0x0), observed (instr_out=0x%08X, is_compressed=0x%X, illegal=0x%X)"
        % (reference_window, CANONICAL_EXPANSION, ref_out, ref_cmp, ref_ill)
    )

    # Focal presentation: same low half, upper half holds the next instruction.
    obs_out, obs_cmp, obs_ill = await _present(dut, full_window)

    assert obs_out == ref_out, (
        "instr_in=0x%08X: expected instr_out=0x%08X (same as zero upper half), "
        "observed 0x%08X (difference mask 0x%08X)"
        % (full_window, ref_out, obs_out, obs_out ^ ref_out)
    )
    assert obs_out == CANONICAL_EXPANSION, (
        "instr_in=0x%08X: expected canonical expansion 0x%08X, observed 0x%08X"
        % (full_window, CANONICAL_EXPANSION, obs_out)
    )
    assert obs_cmp == 1 and ref_cmp == 1, (
        "is_compressed: expected 0x1 in both presentations, observed 0x%X "
        "(zero upper half) and 0x%X (upper half 0x%04X)" % (ref_cmp, obs_cmp, upper_half)
    )
    assert obs_ill == 0 and ref_ill == 0, (
        "illegal: expected 0x0 in both presentations, observed 0x%X "
        "(zero upper half) and 0x%X (upper half 0x%04X)" % (ref_ill, obs_ill, upper_half)
    )

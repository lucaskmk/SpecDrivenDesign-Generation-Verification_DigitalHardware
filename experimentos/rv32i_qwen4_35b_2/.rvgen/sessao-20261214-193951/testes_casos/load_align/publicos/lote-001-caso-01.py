"""C3 extension-policy witness for the purely combinational entity `load_align`.

Focal behavior (the new factor): under the unsigned byte-load selector
(`load_sel = 0b100`, LBU) the byte of `data_read_data` routed by
`data_addr(1 downto 0)` appears verbatim in `load_data(7 downto 0)` and
`load_data(31 downto 8)` is zero-filled, even though the routed byte has its
most significant bit set.

Support only (already witnessed through the public ports, not re-driven here):
the signed byte-load selector on this same word and address proves that
`data_addr(1 downto 0)` routes to the intended byte of the word and that the
routed byte's most significant bit is 1; that transaction observes the
sign-filled result 0xFFFFFF9A.  This case reuses those inputs unchanged and
substitutes only the unsigned selector, so the two results can differ solely in
the upper twenty-four bits.

Standing invariant: `write_data` equals `store_data` bit-for-bit over the full
32-bit width.  The driven store value is unrelated to the loaded field, so any
coupling between the two output paths would show as a mismatch.

The entity has no clock, reset or enable: the single input vector is driven,
allowed to settle, and both outputs are compared over their full width.
"""

import cocotb
from cocotb.triggers import Timer

# Reference word of the support path: bytes 0x17, 0x3C, 0x9A, 0xF0 at offsets
# 00, 01, 10, 11.  Offset 10 selects 0x9A, whose most significant bit is 1.
REF_WORD = 0xF09A3C17
REF_ADDR = 0x00000002           # data_addr(1 downto 0) = 0b10 -> word bits 23:16

SEL_LBU = 0b100                 # unsigned byte load: zero extension

# Fixed store value, unrelated to the loaded field.
STORE_VALUE = 0x12345678

# Sign-filled result of the passing signed-byte case at this word/address.
SIGN_FILLED = 0xFFFFFF9A
# Focal expectation: the same byte, zero-filled into bits 31 downto 8.
ZERO_FILLED = 0x0000009A


def _defined_int(raw, name):
    """Convert an output to int, rejecting undefined/high-impedance levels."""
    try:
        return int(raw)
    except (ValueError, TypeError) as exc:
        raise AssertionError(
            f"{name} carries an undefined or high-impedance level: {exc}"
        ) from exc


@cocotb.test()
async def test_lbu_zero_extends_selected_byte(dut):
    # Initialize every declared input port of the entity to a known value.
    dut.data_read_data.value = REF_WORD
    dut.data_addr.value = REF_ADDR
    dut.load_sel.value = SEL_LBU
    dut.store_data.value = STORE_VALUE

    # Purely combinational: no clock, reset or enable; let the outputs settle.
    await Timer(1, unit="ns")

    load = _defined_int(dut.load_data.value, "load_data")
    store = _defined_int(dut.write_data.value, "write_data")

    # Focal: full-width identity comparison.  0x0000009A states at once that
    # the routed byte is 0x9A verbatim and that bits 31 downto 8 are zero, not
    # sign-filled from the byte's most significant bit.
    assert load == ZERO_FILLED, (
        f"expected load_data 0x{ZERO_FILLED:08X} (zero-extended byte 0x9A), "
        f"observed 0x{load:08X}"
    )

    # Negative control against the passing signed-byte witness: the same word
    # and address under the unsigned byte selector must not reproduce the
    # sign-filled result; the two differ only in the upper twenty-four bits.
    assert load != SIGN_FILLED, (
        f"load_data under the unsigned byte selector must not be the "
        f"sign-extended 0x{SIGN_FILLED:08X}, observed 0x{load:08X}"
    )

    # Standing invariant: the store path forwards store_data bit-for-bit and is
    # unaffected by the load selector, the address or the read word.
    assert store == STORE_VALUE, (
        f"expected write_data 0x{STORE_VALUE:08X}, observed 0x{store:08X}"
    )

"""Cocotb test for the purely combinational entity ``load_align``.

Focal behavior (control class C2, halfword selection): under the unsigned
halfword-load selector (LHU, ``load_sel = 101``), the selected 16-bit field of
``data_read_data`` is routed by ``data_addr(1)`` alone -- ``data_addr(0)`` is
ignored -- and the selected halfword is zero-extended to 32 bits on
``load_data``. The store path (``write_data``) is observed as a witness that it
forwards ``store_data`` unchanged regardless of the load selector or address.

The entity has no clock and no reset; every input is driven to a known value and
combinational settling is allowed with a short timer before sampling.
"""

import cocotb
from cocotb.triggers import Timer


def _read_output(sig, name):
    """Return ``sig`` as an int, asserting it is fully resolved (no X/U/Z)."""
    raw = sig.value
    text = str(raw).lower()
    if text.startswith("0x"):
        text = text[2:]
    assert not ({"x", "u", "z"} & set(text)), (
        f"{name} has unresolved bits (expected only 0/1): {raw}"
    )
    return int(raw)


@cocotb.test()
async def test_lhu_halfword_selected_by_addr_bit1(dut):
    # Reference word whose two halfwords are distinguishable and carry mixed
    # sign bits (bit 15 of each halfword differs):
    #   data_read_data bits 15:0  = 0x3C17  (bit15 = 0)
    #   data_read_data bits 31:16 = 0xF09A  (bit15 = 1)
    word = 0xF09A3C17
    store = 0xDEADBEEF          # full-width, distinctive store operand
    lhu = 0x5                   # load_sel = 101 : unsigned halfword load

    # Zero-extended halfwords expected on load_data.
    low_half = 0x00003C17       # word bits 15:0, chosen when data_addr(1) = 0
    high_half = 0x0000F09A      # word bits 31:16, chosen when data_addr(1) = 1

    # Initialize the inputs that stay constant across the whole test.
    dut.data_read_data.value = word
    dut.store_data.value = store
    dut.load_sel.value = lhu

    # Each entry: (data_addr, expected load_data).
    #   0x00 and 0x02 share data_addr(0) = 0 but differ in data_addr(1)
    #       -> the selected halfword MUST change (0x3C17 -> 0xF09A).
    #   0x00 and 0x01 share data_addr(1) = 0 but differ in data_addr(0)
    #   0x02 and 0x03 share data_addr(1) = 1 but differ in data_addr(0)
    #       -> load_data MUST stay identical (data_addr(0) is ignored).
    cases = (
        (0x00000000, low_half),
        (0x00000001, low_half),
        (0x00000002, high_half),
        (0x00000003, high_half),
    )

    seen = {}
    for addr, expected in cases:
        dut.data_addr.value = addr
        await Timer(1, unit="ns")  # combinational settling, no clock edge

        load_data = _read_output(dut.load_data, "load_data")
        write_data = _read_output(dut.write_data, "write_data")

        assert load_data == expected, (
            f"LHU at data_addr=0x{addr:08X}: expected load_data "
            f"0x{expected:08X}, observed 0x{load_data:08X}"
        )
        # Store path witness: write_data forwards store_data bit-for-bit,
        # independent of the active load selector and the current address.
        assert write_data == store, (
            f"write_data must equal store_data at data_addr=0x{addr:08X}: "
            f"expected 0x{store:08X}, observed 0x{write_data:08X}"
        )
        seen[addr] = load_data

    # State the focal causal relations explicitly.
    # data_addr(1) changes the selected halfword while data_addr(0) is held 0.
    assert seen[0x00000000] != seen[0x00000002], (
        "expected the selected halfword to change when data_addr(1) changes "
        "(data_addr(0) held at 0)"
    )
    # data_addr(0) does not change the selected halfword (data_addr(1) held).
    assert seen[0x00000000] == seen[0x00000001], (
        "expected load_data invariant to data_addr(0) when data_addr(1) = 0"
    )
    assert seen[0x00000002] == seen[0x00000003], (
        "expected load_data invariant to data_addr(0) when data_addr(1) = 1"
    )

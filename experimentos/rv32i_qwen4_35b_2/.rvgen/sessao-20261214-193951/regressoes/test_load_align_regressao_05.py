"""Regression tests for entity load_align (src/load_align.vhd).

Reproduces the failed LB byte-select/sign-extend component test and adds
closely related edge cases: zero extension for the same byte, byte offset
selection, reserved selectors driving a defined zero, and a positive byte
where sign and zero extension agree. The component is purely combinational,
so every test drives all input ports to defined values, waits for settling,
and compares both outputs against constants from the semantic contract.
"""

import cocotb
from cocotb.triggers import Timer


def read_defined_u32(sig, name):
    """Return the integer value of a 32-bit output port.

    For defined inputs the contract guarantees both outputs are fully driven
    to '0'/'1'. A value containing 'U'/'X'/'Z' is reported as an assertion
    failure instead of crashing the integer conversion.
    """
    value = sig.value
    try:
        return int(value)
    except ValueError:
        raise AssertionError(
            f"{name} contains non-0/1 values (U/X/Z); "
            f"expected a fully defined 32-bit word"
        )


@cocotb.test()
async def test_lb_byte_select_and_sign_extend(dut):
    """Reproduction of the failed evidence: LB selects a byte and sign-extends it."""
    # Byte 0x9A (word bits 23:16) has its most significant bit set, so LB
    # must sign-extend it to 0xFFFFFF9A.
    dut.data_read_data.value = 0xF09A3C17
    dut.data_addr.value = 0x00000002
    dut.load_sel.value = 0x0  # LB
    dut.store_data.value = 0xDEADBEEF
    await Timer(1, unit="ns")

    observed = read_defined_u32(dut.load_data, "load_data")
    expected = 0xFFFFFF9A
    assert observed == expected, (
        f"LB sign-extend: expected load_data=0x{expected:08X}, "
        f"observed=0x{observed:08X}"
    )

    observed_store = read_defined_u32(dut.write_data, "write_data")
    assert observed_store == 0xDEADBEEF, (
        f"store forwarding: expected write_data=0xDEADBEEF, "
        f"observed=0x{observed_store:08X}"
    )


@cocotb.test()
async def test_lbu_zero_extend_same_byte(dut):
    """Edge case: the same selected byte under LBU is zero-extended."""
    dut.data_read_data.value = 0xF09A3C17
    dut.data_addr.value = 0x00000002
    dut.load_sel.value = 0x4  # LBU
    dut.store_data.value = 0x00000000
    await Timer(1, unit="ns")

    observed = read_defined_u32(dut.load_data, "load_data")
    expected = 0x0000009A
    assert observed == expected, (
        f"LBU zero-extend: expected load_data=0x{expected:08X}, "
        f"observed=0x{observed:08X}"
    )


@cocotb.test()
async def test_byte_offset_selection(dut):
    """Edge case: data_addr(1 downto 0) selects the byte, used unmasked."""
    dut.data_read_data.value = 0xF09A3C17
    dut.load_sel.value = 0x4  # LBU, so the result is exactly the selected byte
    dut.store_data.value = 0x00000000

    cases = (
        (0x00000000, 0x00000017),
        (0x00000001, 0x0000003C),
        (0x00000002, 0x0000009A),
        (0x00000003, 0x000000F0),
    )
    for addr, expected in cases:
        dut.data_addr.value = addr
        await Timer(1, unit="ns")
        observed = read_defined_u32(dut.load_data, "load_data")
        assert observed == expected, (
            f"LBU at data_addr=0x{addr:08X}: expected load_data=0x{expected:08X}, "
            f"observed=0x{observed:08X}"
        )


@cocotb.test()
async def test_reserved_selector_defined_zero(dut):
    """Edge case: reserved load_sel values drive 0x00000000, never U/X/Z."""
    dut.data_read_data.value = 0xFFFFFFFF
    dut.data_addr.value = 0x00000003
    dut.store_data.value = 0x00000000

    for sel in (0x3, 0x6, 0x7):  # 011, 110, 111
        dut.load_sel.value = sel
        await Timer(1, unit="ns")
        observed = read_defined_u32(dut.load_data, "load_data")
        assert observed == 0x00000000, (
            f"reserved load_sel=0x{sel:X}: expected load_data=0x00000000, "
            f"observed=0x{observed:08X}"
        )


@cocotb.test()
async def test_lb_positive_byte_matches_lbu(dut):
    """Edge case: a positive byte yields the same value under LB and LBU."""
    dut.data_read_data.value = 0xF09A3C17
    dut.data_addr.value = 0x00000000
    dut.store_data.value = 0x00000000

    # Byte 0x17 has its most significant bit clear, so sign and zero
    # extension agree.
    for sel, expected in ((0x0, 0x00000017), (0x4, 0x00000017)):
        dut.load_sel.value = sel
        await Timer(1, unit="ns")
        observed = read_defined_u32(dut.load_data, "load_data")
        assert observed == expected, (
            f"load_sel=0x{sel:X} at offset 00: expected load_data=0x{expected:08X}, "
            f"observed=0x{observed:08X}"
        )

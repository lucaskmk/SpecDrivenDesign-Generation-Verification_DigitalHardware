"""Cocotb test for load_align: address high-bit irrelevance (C6).

Vary only data_addr(31 downto 2) while holding the low selection bits fixed.
load_data must remain identical across all addresses that share the same low
selection bits, regardless of the high address bits. write_data must remain
equal to store_data as a standing invariant over the full 32-bit width.
"""

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_address_high_bits_irrelevance(dut):
    """C6: data_addr(31 downto 2) is irrelevant for every load_sel."""

    # Fix the read word to a value with distinguishable bytes and halfwords.
    # W1 = 0xF09A3C17: bytes 0x17, 0x3C, 0x9A, 0xF0; halfwords 0x3C17, 0xF09A.
    W1 = 0xF09A3C17
    dut.data_read_data.value = W1

    # Fix store_data for the standing invariant check.
    store_val = 0xDEADBEEF
    dut.store_data.value = store_val

    # Fix the load selector to LB (byte-load, sign-extended).
    # LB is encoding 000, not a reserved encoding.
    dut.load_sel.value = 0x0  # LB

    # Hold the low address bits fixed at A(1 downto 0) = 10 (non-zero offset).
    # Byte at offset 2 of W1 is 0x9A (MSB=1), so LB sign-extends to 0xFFFFFF9A.
    expected_load = 0xFFFFFF9A

    # Vary only the high address bits across all-zero, mid-range, and all-one.
    # All addresses below have A(1 downto 0) = 10.
    addresses = [
        0x00000002,  # all-zero high bits (data_addr(31 downto 2) = 0x00000000)
        0x00000022,  # low non-zero high bits
        0x12345672,  # mid-range pattern (data_addr(31 downto 2) = 0x048D159C)
        0xFFFFFFFE,  # all-one high bits (data_addr(31 downto 2) = 0x3FFFFFFF)
        0xFFFFFFF2,  # all-one high bits with different mid bits
    ]

    for addr in addresses:
        dut.data_addr.value = addr
        await Timer(1, unit="ns")

        # load_data must be invariant across all these addresses.
        observed_load = int(dut.load_data.value)
        assert observed_load == expected_load, (
            f"addr=0x{addr:08X}: expected load_data 0x{expected_load:08X}, "
            f"observed 0x{observed_load:08X}"
        )

        # write_data must remain equal to store_data (standing invariant).
        observed_store = int(dut.write_data.value)
        assert observed_store == store_val, (
            f"addr=0x{addr:08X}: expected write_data 0x{store_val:08X}, "
            f"observed 0x{observed_store:08X}"
        )

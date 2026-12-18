"""Phase 1 smoke test for the purely combinational entity `load_align`."""

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lb_byte_select_and_sign_extend(dut):
    # Drive every input port of the entity to a known value.
    dut.data_read_data.value = 0xF09A3C17
    dut.data_addr.value = 0x00000002
    dut.load_sel.value = 0x0  # LB
    dut.store_data.value = 0x00000000

    # The component has no clock: let the combinational outputs settle.
    await Timer(1, unit="ns")

    # data_addr low bits select byte 2 of the word (bits 23:16) = 0x9A, whose
    # most significant bit is 1, so LB sign-extends it to 0xFFFFFF9A.
    observed = int(dut.load_data.value)
    assert observed == 0xFFFFFF9A, (
        f"expected load_data 0xFFFFFF9A, observed 0x{observed:08X}"
    )

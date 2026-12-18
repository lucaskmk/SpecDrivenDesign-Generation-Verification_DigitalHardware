import cocotb
from cocotb.triggers import Timer


def ref_value(index):
    """Reference value V(i) = (i * 0x08040201) xor 0x5A5A5A5A modulo 2^32."""
    return ((index * 0x08040201) ^ 0x5A5A5A5A) & 0xFFFFFFFF


@cocotb.test()
async def test_reg_file_reset_clears_nonzero_register(dut):
    """Asserting rst over a committed nonzero register zeroes both ports at once,
    and the register stays zero after rst is released (no clock edge)."""
    k = 13
    value = ref_value(k)
    assert value != 0x00000000, (
        f"Reference value V({k}) must be nonzero: observed 0x{value:08X}"
    )

    # Drive every input to a known value; clk is driven manually and held low.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = k
    dut.rs2_addr.value = k
    dut.rd_addr.value = k
    dut.rd_data.value = value
    dut.rd_we.value = 1

    # Support: reset to a known state (no clock edge while rst=1).
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: one committing rising edge writes V(k) to register k.
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Support: confirm the stored value on both ports (not counted as coverage).
    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    assert rs1_val == value and rs2_val == value, (
        f"Committed write must read back on both ports: "
        f"expected rs1_data=0x{value:08X} and rs2_data=0x{value:08X}, "
        f"observed rs1_data=0x{rs1_val:08X} and rs2_data=0x{rs2_val:08X}"
    )

    # Focal: assert rst asynchronously with clk held low and no clock edge.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    assert rs1_val == 0x00000000 and rs2_val == 0x00000000, (
        f"Reset over nonzero register x{k} must force both ports to zero immediately: "
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000, "
        f"observed rs1_data=0x{rs1_val:08X} and rs2_data=0x{rs2_val:08X}"
    )

    # Focal: release rst with clk still low and still no rising edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    assert rs1_val == 0x00000000 and rs2_val == 0x00000000, (
        f"Register x{k} must stay cleared after rst is released with no clock edge: "
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000, "
        f"observed rs1_data=0x{rs1_val:08X} and rs2_data=0x{rs2_val:08X}"
    )

import cocotb
from cocotb.triggers import Timer


def reference_value(index):
    """Reference value V(i) = (i * 0x08040201) xor 0x5A5A5A5A modulo 2^32."""
    return ((index * 0x08040201) ^ 0x5A5A5A5A) & 0xFFFFFFFF


@cocotb.test()
async def test_reg_file_single_committed_write_readback(dut):
    """A single committed rising-edge write to a nonzero register is read back on both ports."""
    reg_k = 0x5
    other_reg = 0x1
    value_k = reference_value(reg_k)

    # Reference values must be nonzero and distinct from the idle register content
    assert value_k != 0x00000000, (
        f"Reference value V({reg_k}) must be nonzero: observed 0x{value_k:08X}"
    )

    # Drive every input to a known value; the clock is driven manually so that
    # exactly one rising edge is applied.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.rs1_addr.value = other_reg
    dut.rs2_addr.value = other_reg
    dut.rd_addr.value = 0x0
    dut.rd_data.value = 0x00000000
    dut.rd_we.value = 0
    await Timer(1, unit="ns")

    # Support: assert and release asynchronous reset to reach a known all-zero state
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Focal setup: write enabled for register k, clk still low, reads on another register
    dut.rd_we.value = 1
    dut.rd_addr.value = reg_k
    dut.rd_data.value = value_k
    dut.rs1_addr.value = other_reg
    dut.rs2_addr.value = other_reg
    await Timer(1, unit="ns")

    pre_other_1 = int(dut.rs1_data.value)
    pre_other_2 = int(dut.rs2_data.value)
    assert pre_other_1 == 0x00000000 and pre_other_2 == 0x00000000, (
        f"Before the edge, reads of x{other_reg} must be zero: "
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000, "
        f"observed rs1_data=0x{pre_other_1:08X} and rs2_data=0x{pre_other_2:08X}"
    )

    # Point both read ports at k and check the pre-edge value is still zero
    dut.rs1_addr.value = reg_k
    dut.rs2_addr.value = reg_k
    await Timer(1, unit="ns")

    pre_k_1 = int(dut.rs1_data.value)
    pre_k_2 = int(dut.rs2_data.value)
    assert pre_k_1 == 0x00000000 and pre_k_2 == 0x00000000, (
        f"Before the rising edge, reads of x{reg_k} must be zero: "
        f"expected rs1_data=0x00000000 and rs2_data=0x00000000, "
        f"observed rs1_data=0x{pre_k_1:08X} and rs2_data=0x{pre_k_2:08X}"
    )

    # Exactly one rising edge of clk commits the write
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Deassert write enable after the edge, then return clk low (falling edge, no write)
    dut.rd_we.value = 0
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    post_1 = int(dut.rs1_data.value)
    post_2 = int(dut.rs2_data.value)
    assert post_1 == value_k, (
        f"After the committed write, rs1_data at x{reg_k} must equal V({reg_k}): "
        f"expected 0x{value_k:08X}, observed 0x{post_1:08X}"
    )
    assert post_2 == value_k, (
        f"After the committed write, rs2_data at x{reg_k} must equal V({reg_k}): "
        f"expected 0x{value_k:08X}, observed 0x{post_2:08X}"
    )

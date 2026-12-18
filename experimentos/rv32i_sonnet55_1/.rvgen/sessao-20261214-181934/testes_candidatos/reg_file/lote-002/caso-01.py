import cocotb
from cocotb.triggers import Timer


MASK32 = 0xFFFFFFFF


def ref_value(i):
    """Reference value V(i) = (i * 0x08040201) xor 0x5A5A5A5A modulo 2^32."""
    return ((i * 0x08040201) & MASK32) ^ 0x5A5A5A5A


def check_reads_zero(dut, stage, k):
    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    assert rs1_val == 0x00000000, (
        f"{stage}: with rd_we=0 register x{k} must read zero on rs1_data: "
        f"expected 0x00000000, observed 0x{rs1_val:08X}"
    )
    assert rs2_val == 0x00000000, (
        f"{stage}: with rd_we=0 register x{k} must read zero on rs2_data: "
        f"expected 0x00000000, observed 0x{rs2_val:08X}"
    )


@cocotb.test()
async def test_reg_file_write_disabled_keeps_register_zero(dut):
    """With rd_we = 0, a rising edge must not commit rd_data to a nonzero register."""
    k = 5
    value = ref_value(k)
    assert value != 0x00000000, f"V({k}) must be nonzero, observed 0x{value:08X}"

    # Support: drive all inputs to known values with clk low and apply async reset.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_we.value = 0
    await Timer(1, unit="ns")

    # Release reset, keeping clk low (no rising edge occurs during release).
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Focal setup: same stimulus as a write of V(k) to register k, but rd_we = 0.
    dut.rs1_addr.value = k
    dut.rs2_addr.value = k
    dut.rd_addr.value = k
    dut.rd_data.value = value
    dut.rd_we.value = 0
    await Timer(2, unit="ns")

    # Before the edge, register k reads zero on both ports.
    check_reads_zero(dut, "before rising edge", k)

    # Exactly one rising edge with rd_we held at 0.
    dut.clk.value = 1
    await Timer(2, unit="ns")
    check_reads_zero(dut, "after rising edge", k)

    # Falling edge, with rd_we still 0 for the whole cycle.
    dut.clk.value = 0
    await Timer(2, unit="ns")
    dut.rs1_addr.value = k
    dut.rs2_addr.value = k
    await Timer(2, unit="ns")
    check_reads_zero(dut, "after falling edge", k)

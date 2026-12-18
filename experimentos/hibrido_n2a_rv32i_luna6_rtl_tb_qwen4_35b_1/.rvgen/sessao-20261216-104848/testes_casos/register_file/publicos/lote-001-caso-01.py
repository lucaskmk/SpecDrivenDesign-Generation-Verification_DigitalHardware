import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_async_reset_clears_stored_register(dut):
    """Asynchronous reset clears a previously stored nonzero register
    without waiting for a clock edge."""

    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.read_addr1.value = 0x0
    dut.read_addr2.value = 0x0
    dut.write_enable.value = 0
    dut.write_addr.value = 0x0
    dut.write_data.value = 0x00000000

    # Establish a known zero baseline via asynchronous reset.
    await Timer(2, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support: store a known nonzero value into a nonzero register.
    target_addr = 0x7
    stored_value = 0x13579BDF

    dut.write_enable.value = 1
    dut.write_addr.value = target_addr
    dut.write_data.value = stored_value
    dut.read_addr1.value = target_addr
    dut.read_addr2.value = 0x0

    # A single rising edge samples the write.
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Pre-reset observation: the selected read port returns the stored value.
    await Timer(1, unit="ns")
    pre = int(dut.read_data1.value)
    assert pre == stored_value, (
        f"read_data1 should be 0x{stored_value:08X} before reset, "
        f"got 0x{pre:08X}"
    )

    # Focal witness: assert reset with no clock edge and observe clearing.
    dut.write_enable.value = 0
    dut.write_addr.value = 0x0
    dut.write_data.value = 0x00000000
    dut.rst.value = 1
    # Clock remains low; no rising edge is applied during reset assertion.
    await Timer(2, unit="ns")

    post = int(dut.read_data1.value)
    assert post == 0x00000000, (
        f"read_data1 should be 0x00000000 after asynchronous reset "
        f"assertion without a clock edge, got 0x{post:08X}"
    )

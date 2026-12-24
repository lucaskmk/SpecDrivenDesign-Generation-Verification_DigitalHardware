import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_enabled_write_to_x0_is_ignored(dut):
    """T5 / Rule 2: an enabled write to x0 is ignored and x0 still reads zero."""
    write_word = 0xFFFFFFFF
    expected = 0x00000000

    # Drive every input to a known value while the asynchronous reset is active.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(5, unit="ns")

    # Release reset with clk stable low, away from any rising edge.
    dut.rst.value = 0
    await Timer(5, unit="ns")

    # Present one enabled write of a nonzero word to destination x0.
    dut.we.value = 1
    dut.rd_addr.value = 0x00
    dut.rd_data.value = write_word
    await Timer(5, unit="ns")

    # The write is pending: no rising edge has occurred yet.
    observed = dut.rs1_data.value
    assert observed == expected, (
        f"T5 x0 before edge: rst=0 we=1 rs1_addr=0x00 rs2_addr=0x00 "
        f"rd_addr=0x00 rd_data=0x{write_word:08X}: "
        f"expected rs1_data=0x{expected:08X}, observed rs1_data={observed}"
    )

    # Apply the single rising edge that gives the write its opportunity.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # The write inputs are still held, and x0 must remain zero.
    observed = dut.rs1_data.value
    assert observed == expected, (
        f"T5 x0 after edge: rst=0 we=1 rs1_addr=0x00 rs2_addr=0x00 "
        f"rd_addr=0x00 rd_data=0x{write_word:08X}: "
        f"expected rs1_data=0x{expected:08X}, observed rs1_data={observed}"
    )

    # Leave the DUT inputs idle, disabling the write before clk returns low.
    dut.we.value = 0
    await Timer(4, unit="ns")
    dut.clk.value = 0
    await Timer(5, unit="ns")

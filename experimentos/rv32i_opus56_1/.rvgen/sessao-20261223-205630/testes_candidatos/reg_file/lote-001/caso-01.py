import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_enabled_write_commits_to_nonzero_register(dut):
    """An enabled write stores the full word in the selected nonzero register."""
    dest = 0x05
    # Pattern P(5) = 0xA5000000 + 5 * 0x00010203: nonzero and bit-asymmetric.
    word = 0xA5050A0F

    # Drive every input to a known value; clk is low, so no rising edge occurs.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = dest
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(5, unit="ns")

    # Release the asynchronous reset while clk is stable low.
    dut.rst.value = 0
    await Timer(5, unit="ns")

    # Support check: the destination starts at zero, so the word read later
    # can only come from the write.
    initial = 0x00000000
    observed = dut.rs1_data.value
    assert observed == initial, (
        f"WRITE setup: rst=0 we=0 rs1_addr=0x{dest:02X} rs2_addr=0x00 "
        f"rd_addr=0x00: expected rs1_data=0x{initial:08X}, "
        f"observed rs1_data={observed}"
    )

    # Request the write well before the rising edge.
    dut.rd_addr.value = dest
    dut.rd_data.value = word
    dut.we.value = 1
    await Timer(5, unit="ns")

    # Apply the single rising edge with all other inputs held stable.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = dut.rs1_data.value
    assert observed == word, (
        f"WRITE commit: rst=0 we=1 rs1_addr=0x{dest:02X} rs2_addr=0x00 "
        f"rd_addr=0x{dest:02X} rd_data=0x{word:08X}: "
        f"expected rs1_data=0x{word:08X}, observed rs1_data={observed}"
    )

    # Leave the DUT idle: disable the write before returning clk low.
    dut.we.value = 0
    await Timer(4, unit="ns")
    dut.clk.value = 0
    await Timer(5, unit="ns")

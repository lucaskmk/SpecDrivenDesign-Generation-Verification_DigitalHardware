import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_same_address_write_visibility(dut):
    destination = 0x07
    requested_value = 0xA5C39E71

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = destination
    dut.rs2_addr.value = 0x00
    dut.rd_we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    # Establish the reset-known initial value before requesting the write.
    await Timer(1, unit="ns")
    dut.rst.value = 0
    dut.rd_we.value = 1
    dut.rd_addr.value = destination
    dut.rd_data.value = requested_value
    await Timer(1, unit="ns")

    observed_before = int(dut.rs1_data.value)
    assert observed_before == 0x00000000, (
        f"Expected old rs1_data=0x00000000 before write commit, "
        f"observed 0x{observed_before:08X}"
    )

    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed_after = int(dut.rs1_data.value)
    assert observed_after == requested_value, (
        f"Expected rs1_data=0x{requested_value:08X} after write commit, "
        f"observed 0x{observed_after:08X}"
    )

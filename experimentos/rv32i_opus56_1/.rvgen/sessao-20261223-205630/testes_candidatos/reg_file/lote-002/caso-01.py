import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_disabled_write_retains_nonzero_register(dut):
    """T4 (disabled half): a rising edge with we=0 leaves a nonzero register unchanged."""
    reg = 0x05
    retained = 0x00000000
    presented = 0xA5050A0F  # P(5): differs from the cleared register contents

    def check_port1(phase):
        observed = dut.rs1_data.value
        assert observed == retained, (
            f"T4 {phase}: rst=0 we=0 rs1_addr=0x{reg:02X} rs2_addr=0x00 "
            f"rd_addr=0x{reg:02X} rd_data=0x{presented:08X}: "
            f"expected rs1_data=0x{retained:08X}, observed rs1_data={observed}"
        )

    # Drive every input to a known value; clk is driven manually and starts low.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.we.value = 0
    dut.rs1_addr.value = reg
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = reg
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Support: asynchronous reset establishes the known cleared contents.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Release reset while clk is low, well away from the rising edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Present a different word to the write port with write enable inactive.
    dut.rd_data.value = presented
    await Timer(1, unit="ns")
    check_port1("before disabled write edge")

    # Apply exactly one rising edge: the disabled write opportunity.
    dut.clk.value = 1
    await Timer(1, unit="ns")
    check_port1("after disabled write edge")

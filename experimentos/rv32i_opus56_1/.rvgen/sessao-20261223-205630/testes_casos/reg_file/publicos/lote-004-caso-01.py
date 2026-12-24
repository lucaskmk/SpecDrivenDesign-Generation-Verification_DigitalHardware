import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_read_port_2_returns_selected_register(dut):
    """Read port 2 returns the full word of the nonzero register it selects."""
    reg = 0x16
    word = 0xB1C8570D

    def check_rs2(phase, expected):
        """Compare all 32 bits of rs2_data for the selected register."""
        observed = dut.rs2_data.value
        assert observed == expected, (
            f"T1 port 2 {phase}: rst=0 we=0 rs1_addr=0x00 "
            f"rs2_addr=0x{reg:02X} rd_addr=0x00: "
            f"expected rs2_data=0x{expected:08X}, observed rs2_data={observed}"
        )

    # Drive every input to a known value; clk is driven manually from low.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = reg
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Apply the asynchronous reset and release it away from any clock edge.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support check: the selected register is zero before the write.
    check_rs2("after reset, before write", 0x00000000)

    # Support: commit one enabled write while both read ports select x0.
    dut.rs2_addr.value = 0x00
    dut.we.value = 1
    dut.rd_addr.value = reg
    dut.rd_data.value = word
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Disable writes and clear the write inputs, so that neither rd_addr nor
    # rd_data can account for the value observed on port 2.
    dut.we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Focal observation: only port 2 selects the written register.
    dut.rs2_addr.value = reg
    await Timer(1, unit="ns")
    check_rs2("after write", word)

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge


@cocotb.test()
async def test_x0_write_suppression(dut):
    """A write-enabled transaction targeting x0 is discarded; x0 reads 0x00000000."""
    # Start a single clock for the DUT.
    dut.clk.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input port to a known value before the first observation.
    # Assert asynchronous reset (level-sensitive; no clock edge required).
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Support: release reset; the register file is in normal operation.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Focal stimulus: present one write transaction whose target address
    # selects the hardwired zero register x0, with write-enable asserted
    # and a non-zero write data word, while reset remains inactive.
    dut.rd_addr.value = 0x00      # x0
    dut.rd_write.value = 1
    dut.rd_data.value = 0xDEADBEEF
    # The write port is synchronous: commit the transaction at a rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Observe: select the zero register on both asynchronous read ports.
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    await Timer(1, unit="ns")

    rs1 = int(dut.rs1_data.value)
    rs2 = int(dut.rs2_data.value)
    assert (rs1, rs2) == (0x00000000, 0x00000000), (
        "expected rs1_data=0x00000000 and rs2_data=0x00000000 after a "
        "discarded write to x0, observed rs1_data=0x%08X and rs2_data=0x%08X"
        % (rs1, rs2)
    )

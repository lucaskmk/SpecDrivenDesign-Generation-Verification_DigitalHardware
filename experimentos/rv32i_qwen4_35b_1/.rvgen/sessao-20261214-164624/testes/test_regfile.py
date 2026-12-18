import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_zero_reads(dut):
    # Phase 1 smoke test: one reset-to-output relation only.
    # Relation under test: while rst='1' (asynchronous, active-high), the
    # read ports return 0x00000000 immediately, with no clock edge involved.
    #
    # Ports used, all verified against the declared entity regfile:
    #   inputs  : clk, rst, rs1_addr, rs2_addr, rd_addr, rd_data, rd_write
    #   outputs : rs1_data, rs2_data
    #
    # Drive every input to a known value before the first read.
    dut.clk.value = 0          # clock held low: no rising edge is generated
    dut.rst.value = 1          # asynchronous reset asserted
    dut.rs1_addr.value = 0x00  # x0
    dut.rs2_addr.value = 0x1F  # x31
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0xFFFFFFFF
    dut.rd_write.value = 0     # no write intent during reset

    # Reset is level-sensitive and asynchronous: allow simulation time to
    # settle without observing any clock edge.
    await Timer(1, unit="ns")

    assert (int(dut.rs1_data.value) == 0x00000000 and
            int(dut.rs2_data.value) == 0x00000000), (
        "expected rs1_data=0x00000000 and rs2_data=0x00000000 while rst=1, "
        "observed rs1_data=0x%08X and rs2_data=0x%08X"
        % (int(dut.rs1_data.value), int(dut.rs2_data.value)))

    # Leave the DUT in a known state: reset still asserted, clock idle.
    dut.rst.value = 1
    dut.clk.value = 0

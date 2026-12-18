import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge


@cocotb.test()
async def write_to_x0_is_ignored_and_x0_reads_zero(dut):
    # Drive every input port to a known value before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x1F
    dut.rs2_addr.value = 0x0A
    dut.rd_addr.value = 0x15
    dut.write_data.value = 0xDEADBEEF
    dut.write_en.value = 0

    # Support only: asynchronous reset establishes the all-zero architectural state.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Focal stimulus: a qualifying synchronous write attempt targeting x0.
    dut.write_en.value = 1
    dut.rd_addr.value = 0x00
    dut.write_data.value = 0xCAFEBABE
    await RisingEdge(dut.clk)

    # After the committing edge, stop writing and select x0 on read port 1.
    # The read is asynchronous, so no further clock edge is required.
    dut.write_en.value = 0
    dut.rs1_addr.value = 0x00
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        f"expected rs1_data=0x00000000 after write attempt to x0, got "
        f"0x{int(dut.rs1_data.value):08X}"
    )

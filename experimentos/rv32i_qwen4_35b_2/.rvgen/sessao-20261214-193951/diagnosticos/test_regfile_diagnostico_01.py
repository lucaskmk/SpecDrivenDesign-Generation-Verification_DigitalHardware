import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_regfile_diagnostico_01(dut):
    # Single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Initialize every input port to a defined value.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_write.value = 0
    dut.rd_data.value = 0x00000000

    # Asynchronous reset: assert, let it settle, then release.
    await Timer(2, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Select x[12] on read port 1 and keep it selected across the write edge.
    dut.rs1_addr.value = 0x0C
    await Timer(1, unit="ns")

    # Commit a write of 0xA5A55A5A into x[12] on the next rising edge.
    dut.rd_addr.value = 0x0C
    dut.rd_write.value = 1
    dut.rd_data.value = 0xA5A55A5A
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # The read path is asynchronous: after the committing edge, reading x[12]
    # must return the written value even though rs1_addr never changed.
    observed = int(dut.rs1_data.value)
    assert observed == 0xA5A55A5A, (
        f"expected rs1_data=0xA5A55A5A after writing x[0x0C], "
        f"observed {observed:#010X}"
    )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_drives_reads_to_zero(dut):
    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive every input to a known value.
    dut.rs1_addr.value = 0x1F   # select a nonzero register (x31)
    dut.rs2_addr.value = 0x00   # select x0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    dut.rd_write.value = 0
    dut.rst.value = 0

    # Asynchronous reset asserted without any clock edge.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000, (
        "expected rs1_data=0x00000000 while rst=1 for rs1_addr=0x1F, "
        f"observed 0x{int(dut.rs1_data.value):08X}"
    )

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def synchronous_write_commit_is_visible_on_rs1(dut):
    # Single clock for the DUT; reset is asynchronous and active high.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: establish the all-zero architectural state with reset asserted.
    dut.rst.value = 1
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x0A
    dut.write_data.value = 0x12345678
    dut.write_en.value = 0
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Present a qualifying synchronous write to a non-zero register.
    dut.write_en.value = 1
    dut.rd_addr.value = 0x0A
    dut.write_data.value = 0x12345678
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00

    # Commit the write at the next rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Witness: select the written register on the asynchronous rs1 read port.
    dut.rs1_addr.value = 0x0A
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x12345678, (
        f"expected rs1_data=0x12345678 after rising-edge write to register 0x0A, got "
        f"0x{int(dut.rs1_data.value):08X}"
    )

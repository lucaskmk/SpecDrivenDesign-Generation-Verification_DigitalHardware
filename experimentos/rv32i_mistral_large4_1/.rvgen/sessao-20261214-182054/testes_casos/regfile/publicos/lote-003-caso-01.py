import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def hold_write_en_zero_preserves_register(dut):
    # Representative nonzero register and distinguishable data values.
    r = 0x05
    v_old = 0x11111111
    v_new = 0x22222222

    # Drive every input to a known value before any observation.
    dut.rst.value = 1
    dut.rs1_addr.value = r
    dut.rs2_addr.value = r
    dut.rd_addr.value = r
    dut.write_data.value = 0x00000000
    dut.write_en.value = 0

    # One clock for the DUT; asynchronous reset is asserted before it runs.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    # Support: release reset, then commit v_old to x[r] on a rising edge.
    dut.rst.value = 0
    dut.write_en.value = 1
    dut.rd_addr.value = r
    dut.write_data.value = v_old
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Focal: write_en='0' with the same rd_addr but different write_data
    # must not change architectural state at the next rising edge.
    dut.write_en.value = 0
    dut.rd_addr.value = r
    dut.write_data.value = v_new
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Observe x[r] through both public asynchronous read ports.
    dut.rs1_addr.value = r
    dut.rs2_addr.value = r
    await Timer(1, unit="ns")

    rs1_val = int(dut.rs1_data.value)
    rs2_val = int(dut.rs2_data.value)
    assert rs1_val == v_old, (
        f"expected rs1_data=0x{v_old:08X} after write_en=0 hold edge, "
        f"got 0x{rs1_val:08X}"
    )
    assert rs2_val == v_old, (
        f"expected rs2_data=0x{v_old:08X} after write_en=0 hold edge, "
        f"got 0x{rs2_val:08X}"
    )
    assert rs1_val != v_new and rs2_val != v_new, (
        f"neither read port may show 0x{v_new:08X}; got "
        f"rs1_data=0x{rs1_val:08X}, rs2_data=0x{rs2_val:08X}"
    )

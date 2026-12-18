import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_disabled_write_preserves_register(dut):
    destination = 0x0D
    model = [0x00000000] * 32

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = destination
    dut.rs2_index.value = destination
    dut.rs3_index.value = destination
    dut.rd_index.value = destination
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == model[destination], (
        f"After reset expected 0x{model[destination]:08X}, "
        f"observed 0x{observed:08X}"
    )

    dut.rst.value = 0
    dut.write_enable.value = 0
    dut.write_data.value = 0xA5C39E71

    await RisingEdge(dut.clk)
    if int(dut.rst.value) == 0 and int(dut.write_enable.value) == 1:
        model[destination] = int(dut.write_data.value)

    await Timer(1, unit="ns")
    dut.write_data.value = 0x00000000
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == model[destination], (
        f"After disabled write expected 0x{model[destination]:08X}, "
        f"observed 0x{observed:08X}"
    )

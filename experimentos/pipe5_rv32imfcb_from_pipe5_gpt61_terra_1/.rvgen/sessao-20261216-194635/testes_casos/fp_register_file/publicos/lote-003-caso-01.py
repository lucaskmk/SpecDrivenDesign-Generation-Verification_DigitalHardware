import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


@cocotb.test()
async def test_no_pending_write_data_bypass(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_index.value = 0xD
    dut.rs2_index.value = 0x0
    dut.rs3_index.value = 0x0
    dut.rd_index.value = 0xD
    dut.write_enable.value = 0
    dut.write_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")
    model = [0x00000000] * 32

    dut.rst.value = 0
    dut.write_enable.value = 1
    dut.write_data.value = 0xA5C39E17
    await Timer(1, unit="ns")

    expected = model[0xD]
    observed = int(dut.rs1_data.value)
    assert observed == expected, (
        f"Expected stored value 0x{expected:08X} before the write edge, "
        f"observed 0x{observed:08X}"
    )

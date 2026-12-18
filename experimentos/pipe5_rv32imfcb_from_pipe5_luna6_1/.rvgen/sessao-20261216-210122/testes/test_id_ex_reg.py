import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pc_capture(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.hold.value = 0
    dut.bubble.value = 0
    dut.pc_in.value = 0x12345678
    dut.instr_in.value = 0x00000013
    dut.rs1_data_in.value = 0xA5A5A5A5
    dut.rs2_data_in.value = 0x5A5A5A5A
    dut.valid_in.value = 1

    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")

    assert int(dut.pc_out.value) == 0x12345678, (
        f"expected pc_out=0x12345678, observed 0x{int(dut.pc_out.value):08X}"
    )

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_rs2_data_normal_capture(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.hold.value = 0
    dut.bubble.value = 0
    dut.pc_in.value = 0
    dut.instr_in.value = 0
    dut.rs1_data_in.value = 0
    dut.rs2_data_in.value = 0
    dut.valid_in.value = 0

    await Timer(1, unit="ns")
    dut.rst.value = 0

    # addi x5, x0, 1
    instr = 0x00100293
    expected_rs2 = 0x5A6B7C8D
    dut.pc_in.value = 0x12345678 & 0xFFFFFFFF
    dut.instr_in.value = instr & 0xFFFFFFFF
    dut.rs1_data_in.value = 0xA5B6C7D8 & 0xFFFFFFFF
    dut.rs2_data_in.value = expected_rs2 & 0xFFFFFFFF
    dut.valid_in.value = 1

    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed_rs2 = int(dut.rs2_data_out.value)
    assert observed_rs2 == expected_rs2, (
        f"expected rs2_data_out=0x{expected_rs2:08X}, "
        f"observed 0x{observed_rs2:08X}"
    )

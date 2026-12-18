import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def reset_forces_zero_outputs(dut):
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = 0x1F
    dut.rs2_addr.value = 0x0A
    dut.rd_addr.value = 0x15
    dut.write_data.value = 0xDEADBEEF
    dut.write_en.value = 0

    # Asynchronous reset: outputs must be zero without waiting for a clock edge.
    await Timer(1, unit="ns")

    assert int(dut.rs1_data.value) == 0x00000000 and int(dut.rs2_data.value) == 0x00000000, (
        f"expected rs1_data=rs2_data=0x00000000 during reset, got "
        f"rs1_data=0x{int(dut.rs1_data.value):08X}, rs2_data=0x{int(dut.rs2_data.value):08X}"
    )

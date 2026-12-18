import cocotb
import cocotb.triggers

@cocotb.test()
async def test_mem_if_data_addr_passthrough(dut):
    # Drive all seven inputs to known values, masked to their declared widths.
    dut.alu_result.value = 0x12345678 & 0xFFFFFFFF
    dut.rs2_data.value = 0xA1B2C3D4 & 0xFFFFFFFF
    dut.mem_write.value = 0
    dut.mem_width.value = 0x2 & 0x3
    dut.load_en.value = 0
    dut.load_signed.value = 0
    dut.data_read_data.value = 0xDEADBEEF & 0xFFFFFFFF

    # Combinational settling: mem_if has no clock port.
    await cocotb.triggers.Timer(1, unit="ns")

    # Single direct input-to-output relation: data_addr must equal alu_result.
    assert int(dut.data_addr.value) == 0x12345678, (
        f"expected data_addr=0x12345678, observed data_addr={int(dut.data_addr.value):#010x}"
    )

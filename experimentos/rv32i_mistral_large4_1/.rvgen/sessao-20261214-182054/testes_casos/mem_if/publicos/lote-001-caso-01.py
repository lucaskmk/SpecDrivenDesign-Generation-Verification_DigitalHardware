import cocotb
import cocotb.triggers


@cocotb.test()
async def test_mem_if_mem_write_to_data_write_passthrough(dut):
    # Baseline input vector: word-width access at an aligned address, load disabled.
    alu_result = 0x12345678 & 0xFFFFFFFF
    rs2_data = 0xA1B2C3D4 & 0xFFFFFFFF
    data_read_data = 0xDEADBEEF & 0xFFFFFFFF

    # Drive all seven declared inputs before the first observation.
    dut.alu_result.value = alu_result
    dut.rs2_data.value = rs2_data
    dut.mem_write.value = 0
    dut.mem_width.value = 0x2 & 0x3
    dut.load_en.value = 0
    dut.load_signed.value = 0
    dut.data_read_data.value = data_read_data

    # mem_if is combinational: allow settling, then sample public outputs.
    await cocotb.triggers.Timer(1, unit="ns")

    # Support observation: the already-witnessed data_addr path is undisturbed.
    assert int(dut.data_addr.value) == alu_result, (
        f"expected data_addr=0x{alu_result:08x}, observed data_addr={int(dut.data_addr.value):#010x}"
    )
    # Focal observation: data_write follows mem_write.
    assert int(dut.data_write.value) == 0, (
        f"expected data_write=0, observed data_write={int(dut.data_write.value)}"
    )

    # Change only mem_write from 0 to 1; hold every other input unchanged.
    dut.mem_write.value = 1
    await cocotb.triggers.Timer(1, unit="ns")

    # Support observation remains true after the single-factor change.
    assert int(dut.data_addr.value) == alu_result, (
        f"expected data_addr=0x{alu_result:08x}, observed data_addr={int(dut.data_addr.value):#010x}"
    )
    # Focal observation: store enable passes through to data_write.
    assert int(dut.data_write.value) == 1, (
        f"expected data_write=1, observed data_write={int(dut.data_write.value)}"
    )

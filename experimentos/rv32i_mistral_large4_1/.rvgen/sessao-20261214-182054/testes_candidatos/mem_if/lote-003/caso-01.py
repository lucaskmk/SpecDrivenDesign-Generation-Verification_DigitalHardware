import cocotb
import cocotb.triggers


@cocotb.test()
async def test_mem_if_store_write_data_full_rs2_at_nonzero_byte_offset(dut):
    # Single combinational stimulus vector: valid byte store, load disabled,
    # effective address with nonzero low two bits, distinguishable rs2_data.
    # mem_if has no clock or reset port; driving all inputs initializes it.
    addr = 0x00000013 & 0xFFFFFFFF
    rs2 = 0xA1B2C3D4 & 0xFFFFFFFF
    read_word = 0xDEADBEEF & 0xFFFFFFFF
    width_byte = 0x0 & 0x3

    dut.alu_result.value = addr
    dut.rs2_data.value = rs2
    dut.mem_write.value = 1
    dut.mem_width.value = width_byte
    dut.load_en.value = 0
    dut.load_signed.value = 0
    dut.data_read_data.value = read_word

    # Combinational settling only; no clock edge is used.
    await cocotb.triggers.Timer(1, unit="ns")

    # Sample all five public outputs; only the focal and support facts are asserted.
    data_addr = int(dut.data_addr.value)
    data_write = int(dut.data_write.value)
    data_width = int(dut.data_width.value)
    data_write_data = int(dut.data_write_data.value)
    load_data = int(dut.load_data.value)

    # Support only: store asserted and address passed through unmasked.
    assert data_write == 1, (
        f"expected data_write=1, observed data_write={data_write}"
    )
    assert data_addr == addr, (
        f"expected data_addr=0x{addr:08X}, observed data_addr=0x{data_addr:08X}"
    )

    # Focal behavior: full unshifted rs2_data on data_write_data even though
    # the byte offset selected by the address is nonzero.
    assert data_write_data == rs2, (
        f"expected data_write_data=0x{rs2:08X}, observed data_write_data=0x{data_write_data:08X}"
    )

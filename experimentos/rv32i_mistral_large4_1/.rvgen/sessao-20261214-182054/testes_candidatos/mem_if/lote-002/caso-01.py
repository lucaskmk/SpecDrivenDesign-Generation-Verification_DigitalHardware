import cocotb
import cocotb.triggers


@cocotb.test()
async def test_mem_if_load_en_zero_forces_load_data_zero(dut):
    # mem_if is combinational and has no reset port: initialize by driving
    # every declared input to a known valid value before any observation.
    alu_result = 0x00000011 & 0xFFFFFFFF  # low bits "01" select byte 0xFF
    rs2_data = 0xA1B2C3D4 & 0xFFFFFFFF
    read_word = 0x017FFF80 & 0xFFFFFFFF   # bytes at offsets 0..3: 0x80, 0xFF, 0x7F, 0x01

    dut.alu_result.value = alu_result
    dut.rs2_data.value = rs2_data
    dut.mem_write.value = 0
    dut.mem_width.value = 0x0 & 0x3       # "00" byte access
    dut.load_en.value = 0                  # focal: load disabled
    dut.load_signed.value = 1              # sign extension selected
    dut.data_read_data.value = read_word

    # Combinational settling only; mem_if has no clock port.
    await cocotb.triggers.Timer(1, unit="ns")

    # Sample all five declared outputs.
    data_addr = int(dut.data_addr.value)
    data_write = dut.data_write.value
    data_width = int(dut.data_width.value)
    data_write_data = int(dut.data_write_data.value)
    load_data = int(dut.load_data.value)

    # Focal new evidence: load_en='0' gates load_data to zero even though the
    # selected byte (offset "01" of read_word) is nonzero (0xFF) and
    # load_signed='1' would sign-extend it to 0xFFFFFFFF if enabled.
    assert load_data == 0x00000000, (
        f"expected load_data=0x00000000 when load_en='0', observed load_data={load_data:#010x}"
    )

    # Support only: already-witnessed pass-throughs, not new coverage.
    assert data_addr == alu_result, (
        f"expected data_addr=0x{alu_result:08x}, observed data_addr={data_addr:#010x}"
    )
    assert data_write == 0, (
        f"expected data_write=0 with mem_write='0', observed data_write={data_write}"
    )

    # data_width and data_write_data were sampled per the harness rule; they are
    # not asserted here because this case counts only the disabled-load gate.
    _ = (data_width, data_write_data)

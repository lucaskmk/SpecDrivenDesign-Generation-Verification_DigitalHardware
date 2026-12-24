import cocotb
from cocotb.triggers import Timer


DATA_WIDTH_BYTE = 0x0
DATA_WIDTH_HALF = 0x1
DATA_WIDTH_WORD = 0x2
DATA_WIDTH_NEVER = 0x3


@cocotb.test()
async def test_data_width_reports_halfword_encoding_for_sh(dut):
    """Aligned SH-class access (funct3 = 0x1) reports data_width = 0x1 (halfword)."""
    # Drive every input to a fully defined value: aligned halfword store.
    dut.funct3.value = 0x1
    dut.addr.value = 0x00001236
    dut.mem_read.value = 0
    dut.mem_write.value = 1
    dut.store_data_in.value = 0xCAFE5A3C
    dut.read_data.value = 0x13579BDF

    # Purely combinational component: let the outputs settle, then sample.
    await Timer(1, unit="ns")

    width_value = dut.data_width.value
    assert width_value.is_resolvable, (
        f"data_width is not fully resolved for funct3 0x1: "
        f"expected 0x{DATA_WIDTH_HALF:X}, observed {width_value}"
    )

    observed = int(width_value)

    assert observed != DATA_WIDTH_BYTE, (
        f"data_width reports the byte encoding for a halfword access (funct3 0x1): "
        f"expected 0x{DATA_WIDTH_HALF:X}, observed 0x{observed:X}"
    )
    assert observed != DATA_WIDTH_WORD, (
        f"data_width reports the word encoding for a halfword access (funct3 0x1): "
        f"expected 0x{DATA_WIDTH_HALF:X}, observed 0x{observed:X}"
    )
    assert observed != DATA_WIDTH_NEVER, (
        f"data_width reports the never-produced encoding 0x{DATA_WIDTH_NEVER:X} "
        f"for a halfword access (funct3 0x1): "
        f"expected 0x{DATA_WIDTH_HALF:X}, observed 0x{observed:X}"
    )
    assert observed == DATA_WIDTH_HALF, (
        f"data_width mismatch for aligned SH-class access (funct3 0x1, addr 0x00001236): "
        f"expected 0x{DATA_WIDTH_HALF:X}, observed 0x{observed:X}"
    )

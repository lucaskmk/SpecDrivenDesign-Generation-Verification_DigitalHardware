import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def lbu_zero_extends_negative_byte_zero(dut):
    """LBU at byte offset 0 zero-extends a byte whose MSB is set."""
    dut.funct3.value = 0x4
    dut.is_mem.value = 1
    dut.addr_low.value = 0x0
    dut.data_read_data.value = 0x7FC35A91

    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)
    assert observed == 0x00000091, (
        f"LBU load_data: expected 0x00000091, observed 0x{observed:08X}"
    )

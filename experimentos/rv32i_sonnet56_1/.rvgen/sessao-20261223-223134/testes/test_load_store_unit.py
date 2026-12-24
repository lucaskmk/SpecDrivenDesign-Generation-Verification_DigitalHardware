import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_lb_sign_extends_byte_zero(dut):
    """LB at byte offset 0 sign-extends the selected byte."""
    dut.funct3.value = 0x0
    dut.is_mem.value = 1
    dut.addr_low.value = 0x0
    dut.data_read_data.value = 0x7FC35A91

    await Timer(1, unit="ns")

    observed = int(dut.load_data.value)
    assert observed == 0xFFFFFF91, (
        f"LB load_data: expected 0xFFFFFF91, observed 0x{observed:08X}"
    )

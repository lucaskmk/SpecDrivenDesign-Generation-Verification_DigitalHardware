import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lb_sign_extends_selected_byte(dut):
    """LB (funct3 = 0x0) at addr offset 0x1 sign-extends read_data byte 1."""
    dut.funct3.value = 0x0
    dut.addr.value = 0x00000001
    dut.mem_read.value = 1
    dut.mem_write.value = 0
    dut.store_data_in.value = 0x00000000
    dut.read_data.value = 0x11228044

    await Timer(1, unit="ns")

    expected = 0xFFFFFF80
    observed = int(dut.load_data.value)
    assert observed == expected, (
        f"load_data mismatch for LB at addr offset 0x1 with read_data 0x11228044: "
        f"expected 0x{expected:08X}, observed 0x{observed:08X}"
    )

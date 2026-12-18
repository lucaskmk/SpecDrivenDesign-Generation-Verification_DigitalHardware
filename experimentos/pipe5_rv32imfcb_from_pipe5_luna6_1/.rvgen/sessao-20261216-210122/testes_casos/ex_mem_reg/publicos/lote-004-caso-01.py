import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reserved_width_capture(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.bubble.value = 0
    dut.valid_in.value = 0
    dut.rd_addr_in.value = 5
    dut.result_in.value = 0x13579BDF
    dut.reg_write_in.value = 1
    dut.is_load_in.value = 0
    dut.mem_write_in.value = 1
    dut.mem_width_in.value = 0x2
    dut.mem_addr_in.value = 0x2468ACE3
    dut.store_data_in.value = 0x89ABCDEF

    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Establish a valid-capture witness using an ordinary width encoding.
    dut.valid_in.value = 1
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.valid_out.value) == 1, "Expected valid_out=1 after valid capture"

    dut.clk.value = 0
    await Timer(1, unit="ns")

    # Capture a valid transaction with the reserved width encoding.
    dut.rd_addr_in.value = 9
    dut.result_in.value = 0xECA86420
    dut.reg_write_in.value = 0
    dut.is_load_in.value = 1
    dut.mem_write_in.value = 1
    dut.mem_width_in.value = 0x3
    dut.mem_addr_in.value = 0x10203041
    dut.store_data_in.value = 0x76543210

    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")

    assert int(dut.valid_out.value) == 1, "Expected valid_out=1 after reserved-width capture"
    assert int(dut.mem_width_out.value) == 0x3, (
        f"Expected mem_width_out=0x3, observed 0x{int(dut.mem_width_out.value):X}"
    )

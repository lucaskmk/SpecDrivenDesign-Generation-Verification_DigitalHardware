import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_inactive_drives_zero(dut):
    # Drive every input to a known value.
    dut.mem_data.value = 0x87654321
    dut.addr.value = 0x00000003
    dut.funct3.value = 0x0  # "000" = LB
    dut.load.value = 0      # load inactive

    # Combinational unit: wait for settling.
    await Timer(1, unit="ns")

    # Inactive load must dominate all other inputs and drive a defined zero.
    assert int(dut.result.value) == 0x00000000, (
        f"expected result 0x00000000 when load=0, got {hex(int(dut.result.value))}"
    )

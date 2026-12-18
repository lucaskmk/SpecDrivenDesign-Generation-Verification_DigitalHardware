import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_add(dut):
    dut.instr.value = 0x002081B3  # ADD x3, x1, x2
    dut.rs1_data.value = 0x00000007
    dut.rs2_data.value = 0x00000005
    await Timer(1, unit="ns")
    observed = int(dut.result.value)
    assert observed == 0x0000000C, (
        f"Expected 0x0000000C, observed 0x{observed:08X}"
    )

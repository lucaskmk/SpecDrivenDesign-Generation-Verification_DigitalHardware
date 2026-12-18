import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pc_unit_reset_value(dut):
    """Smoke test: asserting rst forces pc to 0x00000000 and pc_plus4 to 0x00000004."""
    # Drive every input to a known value (no clock edge is applied in this test).
    dut.clk.value = 0
    dut.imm.value = 0x00000100
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.branch_taken.value = 0
    dut.jalr_target.value = 0x00002000

    # Assert the asynchronous reset with no clock edge and wait a short time.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    pc_val = int(dut.pc.value)
    plus4_val = int(dut.pc_plus4.value)

    assert pc_val == 0x00000000 and plus4_val == 0x00000004, (
        f"Reset mismatch: expected pc=0x00000000 and pc_plus4=0x00000004, "
        f"observed pc=0x{pc_val:08X} and pc_plus4=0x{plus4_val:08X}"
    )

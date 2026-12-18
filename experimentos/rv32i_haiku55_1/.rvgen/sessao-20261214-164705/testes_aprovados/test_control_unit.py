import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_control_unit_jal_sets_is_jal(dut):
    """Smoke test: JAL x0, 0 (0x0000006F) asserts is_jal, with no clock."""
    # Drive the only input port to a known value.
    dut.instr.value = 0x0000006F

    # Combinational unit: let the outputs settle without any clock edge.
    await Timer(1, unit="ns")

    # Observe the declared output port and check the expected value.
    observed = int(dut.is_jal.value)
    assert observed == 0x1, f"is_jal expected 0x1 for JAL x0,0 (0x0000006F), observed 0x{observed:X}"

import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_sets_pc_to_zero(dut):
    """Reset-to-output relation: while rst is asserted, instr_addr must be 0x00000000.

    Reset is asynchronous, so no clock edge is required or applied. All input
    ports are driven to known values before the observation.
    """
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    # Instruction word present at address 0x00000000 while reset is asserted.
    dut.instr_data.value = 0x00000013  # ADDI x0, x0, 0
    dut.data_read_data.value = 0x00000000

    # Reset is asynchronous: allow simulation time without any rising edge.
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000000, (
        "expected instr_addr 0x00000000 while rst is asserted, "
        "observed " + hex(int(dut.instr_addr.value))
    )

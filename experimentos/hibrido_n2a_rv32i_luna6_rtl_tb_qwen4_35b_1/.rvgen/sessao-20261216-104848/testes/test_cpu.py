import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reset_forces_instr_addr_zero(dut):
    """Reset-to-output relation: with rst asserted, instr_addr must read 0x00000000.

    Ports exercised (all declared by entity `cpu`):
      inputs  : clk, rst, instr_data, data_read_data
      outputs : instr_addr
    """
    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013  # addi x0, x0, 0
    dut.data_read_data.value = 0x00000000

    # rst is asynchronous and active high: let simulation time propagate it
    # without applying any clock edge.
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 while rst=1, observed 0x{observed:08x}"
    )

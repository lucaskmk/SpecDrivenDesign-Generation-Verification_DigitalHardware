import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pc_reg_clocked_load_of_all_zero_word_while_reset_deasserted(dut):
    # Drive every declared input to a known value before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.next_pc.value = 0x00000000
    await Timer(1, units="ns")

    # Support/precondition: asynchronous reset establishes the all-zero pc.
    assert int(dut.pc.value) == 0x00000000, (
        f"async reset should force pc to 0x00000000, got {hex(int(dut.pc.value))}"
    )

    # Deassert reset away from a clock edge; no load occurs by itself.
    dut.rst.value = 0
    await Timer(1, units="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"pc should hold 0x00000000 until the next rising edge, got {hex(int(dut.pc.value))}"
    )

    # Support/precondition: one verbatim nonzero clocked load establishes a nonzero pc.
    dut.next_pc.value = 0x00000008
    await Timer(1, units="ns")  # clk is still low; next_pc is stable before the edge
    assert int(dut.pc.value) == 0x00000000, (
        f"pc should still be 0x00000000 before the nonzero load edge, got {hex(int(dut.pc.value))}"
    )
    dut.clk.value = 1
    await Timer(1, units="ns")
    assert int(dut.pc.value) == 0x00000008, (
        f"nonzero load should set pc to 0x00000008, got {hex(int(dut.pc.value))}"
    )
    dut.clk.value = 0
    await Timer(1, units="ns")

    # Focal case: with rst deasserted and a nonzero pc established, present the
    # all-zero word on next_pc for exactly one capturing rising edge.
    dut.next_pc.value = 0x00000000
    await Timer(1, units="ns")  # clk is low; sample immediately before the capture
    assert int(dut.rst.value) == 0, (
        f"rst must be deasserted at the focal capture, got {int(dut.rst.value)}"
    )
    assert int(dut.pc.value) == 0x00000008, (
        f"immediately before the focal capture pc must be the prior nonzero word 0x00000008, "
        f"got {hex(int(dut.pc.value))}"
    )

    dut.clk.value = 1
    await Timer(1, units="ns")  # capturing rising edge has settled
    assert int(dut.rst.value) == 0, (
        f"rst must remain deasserted after the focal capture, got {int(dut.rst.value)}"
    )
    assert int(dut.pc.value) == 0x00000000, (
        f"immediately after the focal capture pc must be the loaded all-zero word 0x00000000, "
        f"got {hex(int(dut.pc.value))}"
    )
